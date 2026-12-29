import uuid
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Label = Literal["normal", "attention", "loneliness", "boredom", "peer", "stress", "avoidance", "uncertain"]

Avatar = Literal["", "maya", "leo", "zara", "arjun", "lily", "omar", "amara", "kai"]


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class ClinicianOut(Out):
    id: uuid.UUID
    email: str
    name: str
    job_title: str


class PasswordIn(BaseModel):
    current_password: str = Field(max_length=200)
    new_password: str = Field(min_length=10, max_length=200)


class ChildIn(BaseModel):
    name: Name
    date_of_birth: date
    guardian_name: Name
    consent_date: date
    background: str = Field(default="", max_length=4000)
    avatar: Avatar = ""

    @field_validator("consent_date")
    @classmethod
    def not_in_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("The consent date cannot be in the future")
        return value


class AvatarIn(BaseModel):
    avatar: Avatar


class ChildOut(Out):
    id: uuid.UUID
    name: str
    date_of_birth: date
    age: int
    age_group: str
    guardian_name: str
    consent_date: date
    background: str
    avatar: str
    created_at: datetime
    assessment_count: int = 0
    open_assessment_id: uuid.UUID | None = None
    last_assessment_at: datetime | None = None
    last_cause: str | None = None


class ResponseOut(Out):
    question_id: str
    position: int
    question_text: str
    topic: str
    transcript: str
    source: str
    speech_confidence: float | None
    duration_seconds: float | None
    cause: str
    confidence: str
    probabilities: dict[str, float]
    evidence: list[str]
    explanation: str
    flags: list[str]


class QuestionOut(Out):
    id: str
    position: int
    topic: str
    text: str


class AssessmentRow(Out):
    id: uuid.UUID
    child_id: uuid.UUID
    child_name: str
    child_avatar: str
    age: int
    age_group: str
    status: str
    started_at: datetime
    completed_at: datetime | None
    primary_cause: str | None
    clinician_cause: str | None
    confidence: str | None
    outcome: str | None
    answered: int
    flagged: bool


class AssessmentOut(AssessmentRow):
    guardian_name: str
    reviewed_at: datetime | None
    shares: dict[str, float] | None
    rationale: str | None
    model_version: str | None
    notes: str
    questions: list[QuestionOut]
    responses: list[ResponseOut]


class AssessmentPage(BaseModel):
    items: list[AssessmentRow]
    total: int


class AssessmentStart(BaseModel):
    child_id: uuid.UUID


class TextAnswer(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class AnswerSaved(BaseModel):
    """What the interview screen gets back. The child may see it, so it holds no findings."""

    question_id: str
    transcript: str
    speech_confidence: float | None


class ReviewIn(BaseModel):
    notes: str = Field(default="", max_length=8000)
    clinician_cause: Label | None = None
    sign_off: bool = False
