"""The rules of the assessment workflow. Every lookup is limited to the signed-in clinician."""

import uuid
from collections import Counter
from datetime import UTC, date, datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ml import classifier
from app.models import Assessment, AuditEntry, Child, Clinician, Response
from app.questions import BY_ID, Question, age_group_for, for_age_group

MIN_AGE, MAX_AGE = 3, 12


def audit(db: Session, clinician: Clinician, action: str, record_id: object = "") -> None:
    db.add(AuditEntry(clinician_id=clinician.id, action=action, record_id=str(record_id)))


def age_on(birth: date, day: date) -> int:
    return day.year - birth.year - ((day.month, day.day) < (birth.month, birth.day))


def check_age(birth: date) -> int:
    age = age_on(birth, date.today())
    if not MIN_AGE <= age <= MAX_AGE:
        raise HTTPException(422, f"The interview is designed for children aged {MIN_AGE} to {MAX_AGE}.")
    return age


def get_child(db: Session, me: Clinician, child_id: uuid.UUID) -> Child:
    child = db.scalar(select(Child).where(Child.id == child_id, Child.clinician_id == me.id))
    if child is None:
        raise HTTPException(404, "This child was not found")
    return child


def get_assessment(db: Session, me: Clinician, assessment_id: uuid.UUID, *, lock: bool = False) -> Assessment:
    query = select(Assessment).join(Child).where(Assessment.id == assessment_id, Child.clinician_id == me.id)
    if lock:
        # Reads the current row even if this session has loaded it before.
        query = query.with_for_update(of=Assessment).execution_options(populate_existing=True)
    assessment = db.scalar(query)
    if assessment is None:
        raise HTTPException(404, "This assessment was not found")
    return assessment


def start(db: Session, me: Clinician, child_id: uuid.UUID) -> Assessment:
    """Starts an interview, or returns the one that is already open."""
    child = db.scalar(select(Child).where(Child.id == child_id, Child.clinician_id == me.id).with_for_update())
    if child is None:
        raise HTTPException(404, "This child was not found")
    is_open = select(Assessment).where(Assessment.child_id == child.id, Assessment.status == "in_progress")
    if existing := db.scalar(is_open):
        return existing
    age = check_age(child.date_of_birth)
    assessment = Assessment(child_id=child.id, status="in_progress", age=age, age_group=age_group_for(age))
    db.add(assessment)
    db.flush()
    audit(db, me, "assessment.started", assessment.id)
    db.commit()
    return assessment


def question_for(assessment: Assessment, question_id: str) -> Question:
    question = BY_ID.get(question_id)
    if question is None or question.age_group != assessment.age_group:
        raise HTTPException(404, "This question is not part of the interview")
    return question


def require_status(assessment: Assessment, *allowed: str) -> None:
    if assessment.status not in allowed:
        raise HTTPException(
            409,
            {
                "in_progress": "The interview is not finished yet",
                "completed": "The interview is already finished",
                "reviewed": "This report is signed off and can no longer be changed",
            }[assessment.status],
        )


def save_answer(
    db: Session,
    me: Clinician,
    assessment_id: uuid.UUID,
    question: Question,
    transcript: str,
    *,
    source: str,
    speech_confidence: float | None = None,
    seconds: float | None = None,
) -> Response:
    """Stores or replaces an answer. The slow analysis runs before the row lock is taken."""
    analysis = classifier.analyse(question, transcript)
    assessment = get_assessment(db, me, assessment_id, lock=True)
    require_status(assessment, "in_progress", *(["completed"] if source == "corrected" else []))
    response = db.scalar(
        select(Response).where(Response.assessment_id == assessment.id, Response.question_id == question.id)
    )
    if response is None:
        if source == "corrected":
            raise HTTPException(404, "There is no answer to correct")
        response = Response(assessment_id=assessment.id, question_id=question.id)
        db.add(response)
    response.position = question.position
    response.question_text = question.text
    response.topic = question.topic
    response.transcript = transcript
    response.source = source
    if source != "corrected":
        response.speech_confidence = speech_confidence
        response.duration_seconds = seconds
    response.cause = analysis.label
    response.confidence = analysis.confidence
    response.probabilities = analysis.probabilities
    response.evidence = analysis.evidence
    response.explanation = analysis.explanation
    response.flags = analysis.flags
    db.flush()
    if source == "corrected":
        audit(db, me, "answer.corrected", assessment.id)
    if assessment.status == "completed":
        summarise(db, assessment)
    db.commit()
    return response


def summarise(db: Session, assessment: Assessment) -> None:
    db.refresh(assessment, ["responses"])
    answers = assessment.responses
    overall = classifier.combine([(r.cause, r.probabilities) for r in answers])
    assessment.primary_cause = overall.primary
    assessment.confidence = overall.confidence
    assessment.outcome = overall.outcome
    assessment.shares = overall.shares
    assessment.rationale = classifier.rationale(overall, len(answers), Counter(r.cause for r in answers))
    assessment.model_version = classifier.metrics()["trained_at"]


def complete(db: Session, me: Clinician, assessment_id: uuid.UUID) -> Assessment:
    assessment = get_assessment(db, me, assessment_id, lock=True)
    if assessment.status != "in_progress":
        return assessment
    if not assessment.responses:
        raise HTTPException(409, "Record at least one answer before finishing the interview")
    summarise(db, assessment)
    assessment.status = "completed"
    assessment.completed_at = datetime.now(UTC)
    audit(db, me, "assessment.completed", assessment.id)
    db.commit()
    return assessment


def review(
    db: Session, me: Clinician, assessment_id: uuid.UUID, notes: str, cause: str | None, sign_off: bool
) -> Assessment:
    assessment = get_assessment(db, me, assessment_id, lock=True)
    require_status(assessment, "completed")
    assessment.notes = notes.strip()
    assessment.clinician_cause = cause
    if sign_off:
        assessment.status = "reviewed"
        assessment.reviewed_at = datetime.now(UTC)
        audit(db, me, "assessment.signed_off", assessment.id)
    db.commit()
    return assessment


def questions_of(assessment: Assessment) -> list[Question]:
    return for_age_group(assessment.age_group)
