from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.models.enums import UserRole


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)

def get_for_update(db: Session, user_id: int) -> User | None:
    """Locks the user row until the transaction ends (K20: users are locked first)."""
    return db.get(User, user_id, with_for_update=True, populate_existing=True)

def get_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def create(db: Session, *, full_name: str, email: str, password_hash: str, role: UserRole) -> User:
    user = User(full_name=full_name, email=email, password_hash=password_hash, role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user