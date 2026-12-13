from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ShelterProfile
from app.models.enums import ShelterStatus


def get_by_owner(db: Session, owner_user_id: int) -> ShelterProfile | None:
    return db.scalar(select(ShelterProfile).where(ShelterProfile.owner_user_id == owner_user_id))


def create(db: Session, owner_user_id: int, fields: dict) -> ShelterProfile:
    """Adds a new profile; a new registration request always starts as Pending (K2)."""
    shelter = ShelterProfile(owner_user_id=owner_user_id, status=ShelterStatus.PENDING, **fields)
    db.add(shelter)
    db.flush()
    return shelter


def update(db: Session, shelter: ShelterProfile, fields: dict) -> ShelterProfile:
    """Changes only the given fields; the status is never in `fields`."""
    for key, value in fields.items():
        setattr(shelter, key, value)
    db.flush()
    return shelter
