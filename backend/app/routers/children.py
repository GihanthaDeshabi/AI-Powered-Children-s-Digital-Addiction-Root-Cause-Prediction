import uuid
from datetime import date

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app import services
from app.models import Assessment, Child
from app.questions import age_group_for
from app.schemas import AvatarIn, ChildIn, ChildOut
from app.security import Db, Me

router = APIRouter(prefix="/api/children", tags=["Children"])


def present(child: Child, assessments: list[Assessment]) -> ChildOut:
    age = services.age_on(child.date_of_birth, date.today())
    finished = [a for a in assessments if a.status != "in_progress"]
    last = max(finished, key=lambda a: a.completed_at, default=None)
    open_one = next((a for a in assessments if a.status == "in_progress"), None)
    return ChildOut(
        id=child.id,
        name=child.name,
        date_of_birth=child.date_of_birth,
        age=age,
        age_group=age_group_for(age),
        guardian_name=child.guardian_name,
        consent_date=child.consent_date,
        background=child.background,
        avatar=child.avatar,
        created_at=child.created_at,
        assessment_count=len(finished),
        open_assessment_id=open_one.id if open_one else None,
        last_assessment_at=last.completed_at if last else None,
        last_cause=(last.clinician_cause or last.primary_cause) if last else None,
    )


@router.get("", response_model=list[ChildOut])
def list_children(db: Db, me: Me, search: str = ""):
    query = select(Child).where(Child.clinician_id == me.id).order_by(func.lower(Child.name))
    if search.strip():
        query = query.where(Child.name.icontains(search.strip(), autoescape=True))
    children = db.scalars(query).all()
    grouped: dict[uuid.UUID, list[Assessment]] = {}
    for assessment in db.scalars(select(Assessment).where(Assessment.child_id.in_([c.id for c in children]))):
        grouped.setdefault(assessment.child_id, []).append(assessment)
    return [present(c, grouped.get(c.id, [])) for c in children]


@router.post("", response_model=ChildOut, status_code=201)
def add_child(body: ChildIn, db: Db, me: Me):
    services.check_age(body.date_of_birth)
    if body.consent_date < body.date_of_birth:
        raise HTTPException(422, "The consent date is before the date of birth")
    child = Child(clinician_id=me.id, **body.model_dump())
    db.add(child)
    db.flush()
    services.audit(db, me, "child.added", child.id)
    db.commit()
    return present(child, [])


@router.get("/{child_id}", response_model=ChildOut)
def get_child(child_id: uuid.UUID, db: Db, me: Me):
    child = services.get_child(db, me, child_id)
    return present(child, child.assessments)


@router.put("/{child_id}", response_model=ChildOut)
def update_child(child_id: uuid.UUID, body: ChildIn, db: Db, me: Me):
    child = services.get_child(db, me, child_id)
    if body.date_of_birth != child.date_of_birth:
        services.check_age(body.date_of_birth)
    if body.consent_date < body.date_of_birth:
        raise HTTPException(422, "The consent date is before the date of birth")
    for field, value in body.model_dump().items():
        setattr(child, field, value)
    services.audit(db, me, "child.updated", child.id)
    db.commit()
    return present(child, child.assessments)


@router.put("/{child_id}/avatar", response_model=ChildOut)
def pick_avatar(child_id: uuid.UUID, body: AvatarIn, db: Db, me: Me):
    """The character the child picked as a companion for the interview."""
    child = services.get_child(db, me, child_id)
    child.avatar = body.avatar
    db.commit()
    return present(child, child.assessments)


@router.delete("/{child_id}", status_code=204)
def delete_child(child_id: uuid.UUID, db: Db, me: Me) -> None:
    """Removes the child and every assessment."""
    child = services.get_child(db, me, child_id)
    db.delete(child)
    services.audit(db, me, "child.deleted", child_id)
    db.commit()
