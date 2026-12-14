from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound
from app.models.enums import ShelterStatus
from app.models.shelter_profile import ShelterProfile
from app.repositories import admin_shelter_repository as repository


def list_requests(
    db: Session,
    status: ShelterStatus = ShelterStatus.PENDING,
) -> list[ShelterProfile]:
    return repository.list_requests(db, status)


def decide(
    db: Session,
    shelter_id: int,
    target: ShelterStatus,
) -> ShelterProfile:
    try:
        changed = repository.transition_pending(db, shelter_id, target)

        if not changed:
            if repository.get_by_id(db, shelter_id) is None:
                raise NotFound("The shelter was not found.")
            raise Conflict("Only Pending shelters can be approved or rejected.")

        shelter = repository.get_by_id(db, shelter_id)
        db.commit()
        db.refresh(shelter)
        return shelter
    except Exception:
        db.rollback()
        raise