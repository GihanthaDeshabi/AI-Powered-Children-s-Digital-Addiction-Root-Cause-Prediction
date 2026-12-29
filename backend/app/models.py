import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.causes import LABELS
from app.database import Base

Timestamp = TIMESTAMP(timezone=True)
# The characters in frontend/src/components/Characters.tsx. Empty means none was picked.
AVATARS = ("", "maya", "leo", "zara", "arjun", "lily", "omar", "amara", "kai")
AVATAR_LIST = ", ".join(f"'{avatar}'" for avatar in AVATARS)
LABEL_LIST = ", ".join(f"'{label}'" for label in LABELS)


class Clinician(Base):
    __tablename__ = "clinicians"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    job_title: Mapped[str] = mapped_column(String(120), default="", server_default="")
    password_hash: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(Timestamp, server_default=func.now())


class Child(Base):
    __tablename__ = "children"
    __table_args__ = (
        CheckConstraint("date_of_birth <= consent_date", name="consent_after_birth"),
        CheckConstraint(f"avatar IN ({AVATAR_LIST})", name="avatar"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    clinician_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("clinicians.id", ondelete="RESTRICT"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    date_of_birth: Mapped[date]
    guardian_name: Mapped[str] = mapped_column(String(120))
    consent_date: Mapped[date]
    background: Mapped[str] = mapped_column(Text, default="", server_default="")
    avatar: Mapped[str] = mapped_column(String(10), default="", server_default="")
    created_at: Mapped[datetime] = mapped_column(Timestamp, server_default=func.now())

    assessments: Mapped[list["Assessment"]] = relationship(
        back_populates="child", cascade="all, delete-orphan", passive_deletes=True
    )


class Assessment(Base):
    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint("status IN ('in_progress', 'completed', 'reviewed')", name="status"),
        CheckConstraint("age_group IN ('3-5', '6-8', '9-12')", name="age_group"),
        CheckConstraint(f"primary_cause IN ({LABEL_LIST})", name="primary_cause"),
        CheckConstraint(f"clinician_cause IN ({LABEL_LIST})", name="clinician_cause"),
        CheckConstraint("(status = 'in_progress') = (completed_at IS NULL)", name="completed_at"),
        CheckConstraint("(status = 'reviewed') = (reviewed_at IS NOT NULL)", name="reviewed_at"),
        Index("ix_assessments_child_id_started_at", "child_id", "started_at"),
        # A child has at most one open interview.
        Index("uq_assessments_open", "child_id", unique=True, postgresql_where="status = 'in_progress'"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    child_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("children.id", ondelete="CASCADE"))
    status: Mapped[str] = mapped_column(String(20), default="in_progress")
    age_group: Mapped[str] = mapped_column(String(8))
    age: Mapped[int]
    started_at: Mapped[datetime] = mapped_column(Timestamp, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(Timestamp)
    reviewed_at: Mapped[datetime | None] = mapped_column(Timestamp)
    primary_cause: Mapped[str | None] = mapped_column(String(20))
    confidence: Mapped[str | None] = mapped_column(String(10))
    outcome: Mapped[str | None] = mapped_column(String(20))
    shares: Mapped[dict | None] = mapped_column(JSONB)
    rationale: Mapped[str | None] = mapped_column(Text)
    model_version: Mapped[str | None] = mapped_column(String(40))
    clinician_cause: Mapped[str | None] = mapped_column(String(20))
    notes: Mapped[str] = mapped_column(Text, default="", server_default="")

    child: Mapped[Child] = relationship(back_populates="assessments")
    responses: Mapped[list["Response"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan", passive_deletes=True, order_by="Response.position"
    )


class Response(Base):
    __tablename__ = "responses"
    __table_args__ = (
        UniqueConstraint("assessment_id", "question_id"),
        CheckConstraint(f"cause IN ({LABEL_LIST})", name="cause"),
        CheckConstraint("confidence IN ('high', 'medium', 'low')", name="confidence"),
        CheckConstraint("source IN ('voice', 'typed', 'corrected')", name="source"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    assessment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"))
    question_id: Mapped[str] = mapped_column(String(10))
    position: Mapped[int]
    question_text: Mapped[str] = mapped_column(Text)
    topic: Mapped[str] = mapped_column(String(40))
    transcript: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(10))
    speech_confidence: Mapped[float | None]
    duration_seconds: Mapped[float | None]
    cause: Mapped[str] = mapped_column(String(20))
    confidence: Mapped[str] = mapped_column(String(10))
    probabilities: Mapped[dict] = mapped_column(JSONB)
    evidence: Mapped[list] = mapped_column(JSONB)
    explanation: Mapped[str] = mapped_column(Text)
    flags: Mapped[list] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(Timestamp, server_default=func.now(), onupdate=func.now())

    assessment: Mapped[Assessment] = relationship(back_populates="responses")


class AuditEntry(Base):
    """Who did what to which record. Holds no names or answers, and outlives deleted records."""

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    clinician_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("clinicians.id", ondelete="SET NULL"), index=True)
    action: Mapped[str] = mapped_column(String(40))
    record_id: Mapped[str] = mapped_column(String(40), default="")
    created_at: Mapped[datetime] = mapped_column(Timestamp, server_default=func.now())
