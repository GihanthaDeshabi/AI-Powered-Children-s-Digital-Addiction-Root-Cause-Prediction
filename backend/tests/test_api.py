import csv
import io
import math
import struct
import wave
from datetime import UTC, date, datetime, timedelta

import numpy as np
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from tests.conftest import PASSWORD

from app.main import app
from app.ml import speech
from app.models import Assessment, AuditEntry, Child, Response

STRESS = "I feel worried and scared so I use it to calm down"


def child_body(age=7, **changes):
    birth = date.today() - timedelta(days=int(age * 365.25) + 30)
    return {
        "name": "Test Child", "date_of_birth": str(birth), "guardian_name": "Parent",
        "consent_date": str(date.today()), **changes,
    }  # fmt: skip


def add_child(client, **kwargs):
    response = client.post("/api/children", json=child_body(**kwargs))
    assert response.status_code == 201, response.text
    return response.json()


def interview(client, answer=STRESS, count=10):
    child = add_child(client)
    item = client.post("/api/assessments", json={"child_id": child["id"]}).json()
    for question in item["questions"][:count]:
        saved = client.put(f"/api/assessments/{item['id']}/answers/{question['id']}/text", json={"text": answer})
        assert saved.status_code == 200, saved.text
    return client.post(f"/api/assessments/{item['id']}/complete").json()


# --- signing in ---


def test_sign_in_is_required():
    for path in ("/api/children", "/api/assessments", "/api/overview", "/api/model"):
        assert TestClient(app).get(path).status_code == 401


def test_wrong_password_and_unknown_account_look_the_same(client):
    guest = TestClient(app)
    wrong = guest.post("/api/auth/login", json={"email": "one@clinic.example", "password": "wrong"})
    unknown = guest.post("/api/auth/login", json={"email": "nobody@clinic.example", "password": "wrong"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_repeated_failures_are_blocked(client):
    guest = TestClient(app)
    for _ in range(8):
        guest.post("/api/auth/login", json={"email": "one@clinic.example", "password": "wrong"})
    blocked = guest.post("/api/auth/login", json={"email": "one@clinic.example", "password": PASSWORD})
    assert blocked.status_code == 429


def test_session_cookie_is_protected(client):
    login = client.post("/api/auth/login", json={"email": "one@clinic.example", "password": PASSWORD})
    cookie = login.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie


def test_changing_the_password_ends_other_sessions(client):
    other = TestClient(app)
    other.post("/api/auth/login", json={"email": "one@clinic.example", "password": PASSWORD})
    body = {"current_password": PASSWORD, "new_password": "another-good-password"}
    assert client.post("/api/auth/password", json=body).status_code == 204
    assert client.get("/api/auth/me").status_code == 200
    assert other.get("/api/auth/me").status_code == 401


# --- children ---


@pytest.mark.parametrize("age", [2, 13])
def test_age_limits(client, age):
    assert client.post("/api/children", json=child_body(age=age)).status_code == 422


def test_consent_is_required(client):
    body = child_body()
    del body["consent_date"]
    assert client.post("/api/children", json=body).status_code == 422
    tomorrow = str(date.today() + timedelta(days=1))
    assert client.post("/api/children", json=child_body(consent_date=tomorrow)).status_code == 422


def test_search_treats_wildcards_as_text(client):
    add_child(client, name="Amaya")
    assert len(client.get("/api/children", params={"search": "may"}).json()) == 1
    assert client.get("/api/children", params={"search": "%"}).json() == []


def test_deleting_a_child_deletes_the_assessments(client, db):
    item = interview(client, count=1)
    assert client.delete(f"/api/children/{item['child_id']}").status_code == 204
    for table in (Child, Assessment, Response):
        assert db.scalar(select(func.count()).select_from(table)) == 0
    assert db.scalar(select(func.count()).where(AuditEntry.action == "child.deleted")) == 1


def test_records_of_another_clinician_are_invisible(client, other_client):
    item = interview(client, count=1)
    base = f"/api/assessments/{item['id']}"
    question = item["questions"][0]["id"]
    assert other_client.get("/api/children").json() == []
    assert other_client.get("/api/assessments").json()["total"] == 0
    attempts = [
        other_client.get(f"/api/children/{item['child_id']}"),
        other_client.put(f"/api/children/{item['child_id']}", json=child_body()),
        other_client.delete(f"/api/children/{item['child_id']}"),
        other_client.post("/api/assessments", json={"child_id": item["child_id"]}),
        other_client.get(base),
        other_client.get(f"{base}/answers"),
        other_client.get(f"{base}/export.csv"),
        other_client.put(f"{base}/answers/{question}/text", json={"text": "x"}),
        other_client.patch(f"{base}/answers/{question}", json={"text": "x"}),
        other_client.put(f"{base}/review", json={"notes": "x"}),
        other_client.post(f"{base}/complete"),
        other_client.delete(base),
    ]
    assert {r.status_code for r in attempts} == {404}


# --- assessments ---


def test_whole_workflow(client):
    item = interview(client)
    assert item["status"] == "completed"
    assert item["primary_cause"] == "stress"
    assert item["outcome"] == "explore"
    assert len(item["responses"]) == 10

    base = f"/api/assessments/{item['id']}"
    draft = client.put(f"{base}/review", json={"notes": "Draft", "clinician_cause": "avoidance"}).json()
    assert (draft["status"], draft["clinician_cause"], draft["primary_cause"]) == ("completed", "avoidance", "stress")

    signed = client.put(f"{base}/review", json={"notes": "Final", "clinician_cause": "avoidance", "sign_off": True})
    assert signed.json()["status"] == "reviewed"
    assert client.put(f"{base}/review", json={"notes": "Later"}).status_code == 409

    overview = client.get("/api/overview").json()
    assert (overview["children"], overview["reviewed"], overview["causes"]) == (1, 1, {"avoidance": 1})
    assert client.get("/api/assessments", params={"cause": "avoidance"}).json()["total"] == 1
    assert client.get("/api/assessments", params={"cause": "stress"}).json()["total"] == 0


def test_findings_are_hidden_during_the_interview(client):
    child = add_child(client)
    item = client.post("/api/assessments", json={"child_id": child["id"]}).json()
    url = f"/api/assessments/{item['id']}/answers/{item['questions'][0]['id']}/text"
    saved = client.put(url, json={"text": STRESS}).json()
    assert set(saved) == {"question_id", "transcript", "speech_confidence"}
    assert client.get(f"/api/assessments/{item['id']}").json()["responses"] == []
    assert client.get(f"/api/assessments/{item['id']}/answers").json()[0]["transcript"] == STRESS


def test_starting_twice_continues_the_same_interview(client):
    child = add_child(client)
    first, second = (client.post("/api/assessments", json={"child_id": child["id"]}).json()["id"] for _ in range(2))
    assert first == second


def test_answering_again_replaces_the_answer(client, db):
    child = add_child(client)
    item = client.post("/api/assessments", json={"child_id": child["id"]}).json()
    url = f"/api/assessments/{item['id']}/answers/{item['questions'][0]['id']}/text"
    client.put(url, json={"text": "first"})
    client.put(url, json={"text": "second"})
    assert db.scalars(select(Response.transcript)).all() == ["second"]


def test_rules_of_an_interview(client):
    child = add_child(client, age=7)
    item = client.post("/api/assessments", json={"child_id": child["id"]}).json()
    base = f"/api/assessments/{item['id']}"
    assert item["age_group"] == "6-8"
    assert client.post(f"{base}/complete").status_code == 409
    assert client.get(f"{base}/export.csv").status_code == 409
    assert client.put(f"{base}/answers/9-12-1/text", json={"text": "x"}).status_code == 404
    assert client.put(f"{base}/answers/6-8-1/text", json={"text": "  "}).status_code == 422
    client.put(f"{base}/answers/6-8-1/text", json={"text": "I like it"})
    client.post(f"{base}/complete")
    assert client.put(f"{base}/answers/6-8-1/text", json={"text": "x"}).status_code == 409


def test_correcting_a_transcript_recalculates_the_result(client):
    item = interview(client, answer="I don't know", count=5)
    assert item["primary_cause"] == "uncertain"
    for question in item["questions"][:5]:
        url = f"/api/assessments/{item['id']}/answers/{question['id']}"
        item = client.patch(url, json={"text": "I am bored and there is nothing to do"}).json()
    assert item["primary_cause"] == "boredom"
    assert {r["source"] for r in item["responses"]} == {"corrected"}


def test_safeguarding_flags_reach_the_overview(client):
    item = interview(client, answer="My uncle hits me", count=1)
    assert item["flagged"] and item["responses"][0]["flags"] == ["Possible physical harm"]
    assert client.get("/api/overview").json()["flagged"] == 1


def test_export_disarms_formulas(client):
    item = interview(client, answer="=HYPERLINK(1)", count=1)
    export = client.get(f"/api/assessments/{item['id']}/export.csv")
    rows = list(csv.reader(io.StringIO(export.text.lstrip("\ufeff"))))
    assert rows[1][1] == "'=HYPERLINK(1)"
    assert "Test" not in export.headers["content-disposition"]


def test_one_open_interview_is_enforced_by_the_database(client, db):
    child = add_child(client)
    client.post("/api/assessments", json={"child_id": child["id"]})
    with pytest.raises(IntegrityError):
        db.execute(
            text(
                "INSERT INTO assessments (id, child_id, status, age_group, age) VALUES (gen_random_uuid(), :c, 'in_progress', '6-8', 7)"
            ),
            {"c": child["id"]},
        )


# --- voice ---


def tone(seconds=1.0, volume=0.0) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(16000)
        for n in range(int(16000 * seconds)):
            file.writeframes(struct.pack("<h", int(32767 * volume * math.sin(n / 6))))
    return out.getvalue()


def test_voice_answer_is_stored_without_audio(client, db, monkeypatch):
    monkeypatch.setattr(speech, "transcribe", lambda _: speech.Transcript("I play with my family", 0.91, 2.5))
    child = add_child(client)
    item = client.post("/api/assessments", json={"child_id": child["id"]}).json()
    url = f"/api/assessments/{item['id']}/answers/6-8-1/audio"
    assert client.put(url, files={"audio": b"recording"}).json()["transcript"] == "I play with my family"
    stored = db.scalar(select(Response))
    assert (stored.source, stored.speech_confidence, stored.duration_seconds) == ("voice", 0.91, 2.5)
    assert not [c for c in Response.__table__.columns if "audio" in c.name]


def test_unusable_recordings_are_explained(client):
    child = add_child(client)
    item = client.post("/api/assessments", json={"child_id": child["id"]}).json()
    url = f"/api/assessments/{item['id']}/answers/6-8-1/audio"
    damaged = client.put(url, files={"audio": b"not audio"})
    assert damaged.status_code == 422 and "could not be read" in damaged.json()["detail"]
    silent = client.put(url, files={"audio": tone()})
    assert silent.status_code == 422 and "No speech" in silent.json()["detail"]


def test_quiet_and_loud_recordings_reach_the_model_equally_loud():
    voice = np.sin(np.arange(16000) / 6).astype(np.float32)
    quiet, loud = speech.prepare(voice * 0.02)[0], speech.prepare(voice * 0.9)[0]
    assert np.allclose(quiet, loud, atol=0.01) and len(quiet) == 32000 and not quiet[:8000].any()


def test_long_recordings_are_cut_in_a_pause_and_nothing_is_lost():
    samples = np.random.default_rng(0).uniform(-1, 1, 50 * 16000).astype(np.float32)
    samples[15 * 16000 : 16 * 16000] = 0
    parts = speech.split(samples)
    assert 15 * 16000 <= len(parts[0]) <= 16 * 16000
    assert max(map(len, parts)) <= 20 * 16000 and np.array_equal(np.concatenate(parts), samples)


# --- server ---


def test_unknown_api_paths_and_files_outside_the_frontend(client):
    assert client.get("/api/nothing").status_code == 404
    assert "JWT_SECRET" not in client.get("/%2e%2e/%2e%2e/.env").text


def test_security_headers(client):
    headers = client.get("/api/health").headers
    assert headers["x-frame-options"] == "DENY"
    assert headers["cache-control"] == "no-store"
    assert "default-src 'self'" in headers["content-security-policy"]


def test_picked_character_is_shown_with_the_reports(client):
    child = add_child(client)
    assert child["avatar"] == ""
    assert client.put(f"/api/children/{child['id']}/avatar", json={"avatar": "zara"}).json()["avatar"] == "zara"
    started = client.post("/api/assessments", json={"child_id": child["id"]}).json()
    assert started["child_avatar"] == "zara"
    assert client.put(f"/api/children/{child['id']}/avatar", json={"avatar": "pip"}).status_code == 422


def test_months_of_the_overview_cross_the_year():
    from app.routers.overview import last_months

    months = last_months(datetime(2026, 2, 28, tzinfo=UTC))
    assert months == ["2025-09", "2025-10", "2025-11", "2025-12", "2026-01", "2026-02"]


def test_finished_interviews_count_in_the_current_month(client):
    interview(client, count=1)
    activity = client.get("/api/overview").json()["activity"]
    assert [m["interviews"] for m in activity] == [0, 0, 0, 0, 0, 1]
