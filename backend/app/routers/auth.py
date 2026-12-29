from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import func, select

from app import security, services
from app.models import Clinician
from app.schemas import ClinicianOut, LoginIn, PasswordIn
from app.security import Db, Me

router = APIRouter(prefix="/api/auth", tags=["Sign in"])


@router.post("/login", response_model=ClinicianOut)
def login(body: LoginIn, request: Request, response: Response, db: Db):
    email = body.email.lower()
    keys = (f"email:{email}", f"client:{request.client.host if request.client else ''}")
    security.limiter.check(*keys)
    clinician = db.scalar(select(Clinician).where(func.lower(Clinician.email) == email))
    if not security.verify_password(clinician.password_hash if clinician else None, body.password):
        security.limiter.failed(*keys)
        raise HTTPException(401, "The e-mail address or password is not correct")
    security.limiter.succeeded(*keys)
    services.audit(db, clinician, "signed_in")
    db.commit()
    security.set_session(response, clinician)
    return clinician


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    security.clear_session(response)


@router.get("/me", response_model=ClinicianOut)
def me(me: Me):
    return me


@router.post("/password", status_code=204)
def change_password(body: PasswordIn, response: Response, db: Db, me: Me) -> None:
    if not security.verify_password(me.password_hash, body.current_password):
        raise HTTPException(422, "The current password is not correct")
    me.password_hash = security.hash_password(body.new_password)
    services.audit(db, me, "password.changed")
    db.commit()
    security.set_session(response, me)
