from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy import func, select

from app.causes import CAUSES
from app.ml import classifier
from app.models import Assessment, Child, Response
from app.security import Db, Me

router = APIRouter(prefix="/api", tags=["Overview"])


MONTHS = 6


def last_months(today: datetime) -> list[str]:
    """The current month and the ones before it, oldest first, as YYYY-MM."""
    index = today.year * 12 + today.month - 1
    return [f"{i // 12}-{i % 12 + 1:02}" for i in range(index - MONTHS + 1, index + 1)]


@router.get("/overview")
def overview(db: Db, me: Me) -> dict:
    mine = Child.clinician_id == me.id
    statuses = dict(
        db.execute(select(Assessment.status, func.count()).join(Child).where(mine).group_by(Assessment.status)).all()
    )
    final = func.coalesce(Assessment.clinician_cause, Assessment.primary_cause)
    causes = dict(
        db.execute(
            select(final, func.count()).join(Child).where(mine, Assessment.status != "in_progress").group_by(final)
        ).all()
    )
    flagged = db.scalar(
        select(func.count(func.distinct(Assessment.id)))
        .join(Child, Child.id == Assessment.child_id)
        .join(Response, Response.assessment_id == Assessment.id)
        .where(mine, Assessment.status == "completed", func.jsonb_array_length(Response.flags) > 0)
    )
    month = func.to_char(func.timezone("UTC", Assessment.completed_at), "YYYY-MM")
    per_month = dict(
        db.execute(
            select(month, func.count()).join(Child).where(mine, Assessment.status != "in_progress").group_by(month)
        ).all()
    )
    return {
        "children": db.scalar(select(func.count()).select_from(Child).where(mine)),
        "in_progress": statuses.get("in_progress", 0),
        "awaiting_review": statuses.get("completed", 0),
        "reviewed": statuses.get("reviewed", 0),
        "flagged": flagged,
        "causes": causes,
        "activity": [{"month": m, "interviews": per_month.get(m, 0)} for m in last_months(datetime.now(UTC))],
    }


@router.get("/causes")
def causes() -> dict:
    return CAUSES


@router.get("/model")
def model(me: Me) -> dict:
    return classifier.metrics()
