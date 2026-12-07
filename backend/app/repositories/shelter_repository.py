from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ShelterProfile


def get_by_owner(db: Session, owner_user_id: int) -> ShelterProfile | None:
    return db.scalar(select(ShelterProfile).where(ShelterProfile.owner_user_id == owner_user_id))