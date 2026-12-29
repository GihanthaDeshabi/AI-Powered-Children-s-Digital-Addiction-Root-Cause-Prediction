"""Adds a clinician account, or sets a new password: python scripts/dev.py user EMAIL "FULL NAME" """

import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from sqlalchemy import func, select

from app.database import session_factory
from app.models import Clinician
from app.security import hash_password

if len(sys.argv) != 3 or "@" not in sys.argv[1]:
    sys.exit('Usage: python scripts/dev.py user EMAIL "FULL NAME"')
email, name = sys.argv[1].lower(), sys.argv[2].strip()
password = getpass.getpass("Password (at least 10 characters): ")
if len(password) < 10:
    sys.exit("The password is too short")
with session_factory()() as db:
    clinician = db.scalar(select(Clinician).where(func.lower(Clinician.email) == email)) or Clinician(email=email)
    clinician.name, clinician.password_hash = name, hash_password(password)
    db.add(clinician)
    db.commit()
print(f"> {email} can sign in")
