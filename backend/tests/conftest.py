import os

os.environ.setdefault("JWT_SECRET", "test-only-secret-that-is-long-enough-1234")
os.environ["WARM_MODELS"] = "false"

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import security
from app.config import get_settings
from app.database import get_engine, session_factory
from app.main import app
from app.models import Clinician

PASSWORD = "a-good-password"
PASSWORD_HASH = security.hash_password(PASSWORD)


@pytest.fixture(scope="session", autouse=True)
def schema():
    if not get_settings().database_url.endswith("_test"):
        pytest.exit("The tests delete all data and only run against a database whose name ends with _test")
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def empty_database():
    with get_engine().begin() as db:
        db.execute(text("TRUNCATE clinicians, children, assessments, responses, audit_log RESTART IDENTITY"))
    security.limiter = security.LoginLimiter()


@pytest.fixture
def db():
    with session_factory()() as session:
        yield session


def sign_in(db, email: str) -> TestClient:
    db.add(Clinician(email=email, name="Dr. Test", password_hash=PASSWORD_HASH))
    db.commit()
    client = TestClient(app)
    assert client.post("/api/auth/login", json={"email": email, "password": PASSWORD}).status_code == 200
    return client


@pytest.fixture
def client(db):
    return sign_in(db, "one@clinic.example")


@pytest.fixture
def other_client(db):
    return sign_in(db, "two@clinic.example")
