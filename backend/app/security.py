import hashlib
import threading
import time
import uuid
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Clinician

COOKIE = "session"
hasher = PasswordHasher()
# Checked when the e-mail address is unknown, so that both cases take equally long.
DUMMY_HASH = hasher.hash("no such account")


def hash_password(password: str) -> str:
    return hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    try:
        return hasher.verify(password_hash or DUMMY_HASH, password) and password_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def _fingerprint(clinician: Clinician) -> str:
    # Part of the token, so that changing the password ends all earlier sessions.
    return hashlib.sha256(clinician.password_hash.encode()).hexdigest()[:16]


def set_session(response: Response, clinician: Clinician) -> None:
    settings = get_settings()
    lifetime = timedelta(hours=settings.session_hours)
    token = jwt.encode(
        {"sub": str(clinician.id), "pwd": _fingerprint(clinician), "exp": datetime.now(UTC) + lifetime},
        settings.jwt_secret,
        algorithm="HS256",
    )
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(lifetime.total_seconds()),
        httponly=True,
        samesite="strict",
        secure=settings.cookie_secure,
    )


def clear_session(response: Response) -> None:
    response.delete_cookie(COOKIE, httponly=True, samesite="strict", secure=get_settings().cookie_secure)


def current_clinician(
    db: Annotated[Session, Depends(get_db)], session: Annotated[str | None, Cookie()] = None
) -> Clinician:
    error = HTTPException(401, "Please sign in")
    if not session:
        raise error
    try:
        claims = jwt.decode(session, get_settings().jwt_secret, algorithms=["HS256"])
        clinician = db.get(Clinician, uuid.UUID(claims["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise error from None
    if clinician is None or claims.get("pwd") != _fingerprint(clinician):
        raise error
    return clinician


class LoginLimiter:
    """Counts failed sign-ins in memory. Enough for the single server process this app runs as."""

    WINDOW = 15 * 60

    def __init__(self) -> None:
        self._failures: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, *keys: str) -> None:
        limit, now = get_settings().login_attempts, time.monotonic()
        with self._lock:
            for key in keys:
                failures = self._failures.get(key)
                while failures and failures[0] < now - self.WINDOW:
                    failures.popleft()
                if failures is not None and not failures:
                    del self._failures[key]
                if failures and len(failures) >= limit:
                    raise HTTPException(429, "Too many failed attempts. Please wait 15 minutes and try again.")

    def failed(self, *keys: str) -> None:
        with self._lock:
            for key in keys:
                self._failures[key].append(time.monotonic())

    def succeeded(self, *keys: str) -> None:
        with self._lock:
            for key in keys:
                self._failures.pop(key, None)


limiter = LoginLimiter()
Db = Annotated[Session, Depends(get_db)]
Me = Annotated[Clinician, Depends(current_clinician)]
