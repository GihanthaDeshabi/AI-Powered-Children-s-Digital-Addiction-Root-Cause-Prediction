import csv
import io
import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import Response as RawResponse
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app import services
from app.causes import cause_name
from app.config import get_settings
from app.ml import speech
from app.models import Assessment, Child
from app.schemas import (
    AnswerSaved,
    AssessmentOut,
    AssessmentPage,
    AssessmentRow,
    AssessmentStart,
    Label,
    QuestionOut,
    ResponseOut,
    ReviewIn,
    TextAnswer,
)  # fmt: skip
from app.security import Db, Me

router = APIRouter(prefix="/api/assessments", tags=["Assessments"])


def row(a: Assessment) -> AssessmentRow:
    return AssessmentRow(
        id=a.id,
        child_id=a.child_id,
        child_name=a.child.name,
        child_avatar=a.child.avatar,
        age=a.age,
        age_group=a.age_group,
        status=a.status,
        started_at=a.started_at,
        completed_at=a.completed_at,
        primary_cause=a.primary_cause,
        clinician_cause=a.clinician_cause,
        confidence=a.confidence,
        outcome=a.outcome,
        answered=len(a.responses),
        flagged=any(r.flags for r in a.responses),
    )


def full(a: Assessment) -> AssessmentOut:
    return AssessmentOut(
        **row(a).model_dump(),
        guardian_name=a.child.guardian_name,
        reviewed_at=a.reviewed_at,
        shares=a.shares,
        rationale=a.rationale,
        model_version=a.model_version,
        notes=a.notes,
        questions=[QuestionOut.model_validate(q) for q in services.questions_of(a)],
        # Findings stay hidden while the interview is open, because the child sees that screen.
        responses=[] if a.status == "in_progress" else [ResponseOut.model_validate(r) for r in a.responses],
    )


@router.get("", response_model=AssessmentPage)
def list_assessments(
    db: Db,
    me: Me,
    search: str = "",
    child_id: uuid.UUID | None = None,
    status: Literal["in_progress", "completed", "reviewed"] | None = None,
    cause: Label | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    query = select(Assessment).join(Child).where(Child.clinician_id == me.id)
    if search.strip():
        query = query.where(Child.name.icontains(search.strip(), autoescape=True))
    if child_id:
        query = query.where(Assessment.child_id == child_id)
    if status:
        query = query.where(Assessment.status == status)
    if cause:
        query = query.where(func.coalesce(Assessment.clinician_cause, Assessment.primary_cause) == cause)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(
        query.options(selectinload(Assessment.responses), selectinload(Assessment.child))
        .order_by(Assessment.started_at.desc(), Assessment.id)
        .limit(limit)
        .offset(offset)
    )
    return AssessmentPage(items=[row(a) for a in rows], total=total or 0)


@router.post("", response_model=AssessmentOut, status_code=201)
def start(body: AssessmentStart, db: Db, me: Me):
    return full(services.start(db, me, body.child_id))


@router.get("/{assessment_id}", response_model=AssessmentOut)
def get(assessment_id: uuid.UUID, db: Db, me: Me):
    return full(services.get_assessment(db, me, assessment_id))


@router.get("/{assessment_id}/answers", response_model=list[AnswerSaved])
def answers(assessment_id: uuid.UUID, db: Db, me: Me):
    """The transcripts recorded so far, so that an interrupted interview can continue."""
    return [
        AnswerSaved.model_validate(r, from_attributes=True)
        for r in services.get_assessment(db, me, assessment_id).responses
    ]


@router.put("/{assessment_id}/answers/{question_id}/audio", response_model=AnswerSaved)
def answer_by_voice(assessment_id: uuid.UUID, question_id: str, audio: Annotated[UploadFile, File()], db: Db, me: Me):
    assessment = services.get_assessment(db, me, assessment_id)
    services.require_status(assessment, "in_progress")
    question = services.question_for(assessment, question_id)
    limit = get_settings().max_audio_mb * 1024 * 1024
    data = audio.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "This recording is too long")
    db.rollback()  # gives the database connection back while the recording is transcribed
    try:
        heard = speech.transcribe(data)
    except speech.SpeechError as error:
        raise HTTPException(422, str(error)) from error
    response = services.save_answer(
        db, me, assessment_id, question, heard.text,
        source="voice", speech_confidence=heard.confidence, seconds=heard.seconds,
    )  # fmt: skip
    return AnswerSaved.model_validate(response, from_attributes=True)


@router.put("/{assessment_id}/answers/{question_id}/text", response_model=AnswerSaved)
def answer_by_text(assessment_id: uuid.UUID, question_id: str, body: TextAnswer, db: Db, me: Me):
    question = services.question_for(services.get_assessment(db, me, assessment_id), question_id)
    response = services.save_answer(db, me, assessment_id, question, body.text, source="typed")
    return AnswerSaved.model_validate(response, from_attributes=True)


@router.patch("/{assessment_id}/answers/{question_id}", response_model=AssessmentOut)
def correct_transcript(assessment_id: uuid.UUID, question_id: str, body: TextAnswer, db: Db, me: Me):
    """Replaces a transcript after the interview and recalculates the result."""
    question = services.question_for(services.get_assessment(db, me, assessment_id), question_id)
    services.save_answer(db, me, assessment_id, question, body.text, source="corrected")
    return full(services.get_assessment(db, me, assessment_id))


@router.post("/{assessment_id}/complete", response_model=AssessmentOut)
def complete(assessment_id: uuid.UUID, db: Db, me: Me):
    return full(services.complete(db, me, assessment_id))


@router.put("/{assessment_id}/review", response_model=AssessmentOut)
def review(assessment_id: uuid.UUID, body: ReviewIn, db: Db, me: Me):
    return full(services.review(db, me, assessment_id, body.notes, body.clinician_cause, body.sign_off))


@router.delete("/{assessment_id}", status_code=204)
def delete(assessment_id: uuid.UUID, db: Db, me: Me) -> None:
    db.delete(services.get_assessment(db, me, assessment_id, lock=True))
    services.audit(db, me, "assessment.deleted", assessment_id)
    db.commit()


def safe_cell(value: object) -> object:
    """Stops a spreadsheet from running a transcript that starts like a formula."""
    return f"'{value}" if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


@router.get("/{assessment_id}/export.csv")
def export_csv(assessment_id: uuid.UUID, db: Db, me: Me):
    assessment = services.get_assessment(db, me, assessment_id)
    services.require_status(assessment, "completed", "reviewed")
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Question", "Transcript", "Indication", "Confidence", "Evidence", "Alerts"])
    for r in assessment.responses:
        cells = [
            r.question_text,
            r.transcript,
            cause_name(r.cause),
            r.confidence,
            "; ".join(r.evidence),
            "; ".join(r.flags),
        ]
        writer.writerow([safe_cell(c) for c in cells])
    services.audit(db, me, "assessment.exported", assessment.id)
    db.commit()
    name = f"assessment-{assessment.completed_at:%Y-%m-%d}-{str(assessment.id)[:8]}.csv"
    return RawResponse(
        "\ufeff" + out.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )
