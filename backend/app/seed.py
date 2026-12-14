"""Create the first admin account (A-03).

Admin accounts are not created through public registration. This script runs on
every container start (see backend/Dockerfile) and is safe to run repeatedly:
if the admin already exists, nothing is changed.

Usage:  python -m app.seed   (reads ADMIN_EMAIL and ADMIN_PASSWORD from the environment)
"""

import bcrypt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.enums import UserRole
from app.models.user import User

ADMIN_FULL_NAME = "Administrator"
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_BYTES = 72  # bcrypt limit


def seed_admin(db: Session, email: str, password: str) -> str:
    """Create the admin account if needed.

    Returns "skipped", "exists" or "created".
    """
    email = email.strip().lower()
    if not email or not password:
        return "skipped"

    if not MIN_PASSWORD_LENGTH <= len(password.encode("utf-8")) <= MAX_PASSWORD_BYTES:
        raise ValueError(
            f"ADMIN_PASSWORD must be {MIN_PASSWORD_LENGTH}-{MAX_PASSWORD_BYTES} characters long."
        )

    if db.scalar(select(User).where(User.email == email)) is not None:
        return "exists"

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12))
    db.add(
        User(
            full_name=ADMIN_FULL_NAME,
            email=email,
            password_hash=password_hash.decode("utf-8"),
            role=UserRole.ADMIN,
            banned=False,
        )
    )
    db.commit()
    return "created"


MESSAGES = {
    "skipped": "Admin seed skipped: ADMIN_EMAIL or ADMIN_PASSWORD is not set.",
    "exists": "Admin seed: an account with ADMIN_EMAIL already exists, nothing changed.",
    "created": "Admin seed: admin account created.",
}


def main() -> str:
    with SessionLocal() as db:
        result = seed_admin(db, settings.admin_email, settings.admin_password)
    print(MESSAGES[result], flush=True)
    return result


if __name__ == "__main__":
    main()
