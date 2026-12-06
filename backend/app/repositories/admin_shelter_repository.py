from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.enums import ShelterStatus
from app.models.shelter_profile import ShelterProfile


def list_requests(
    db: Session,
    status: ShelterStatus = ShelterStatus.PENDING,
) -> list[ShelterProfile]:
    statement = (
        select(ShelterProfile)
        .where(ShelterProfile.status == status)
        .order_by(ShelterProfile.id)
    )
    return list(db.scalars(statement).all())


def get_by_id(db: Session, shelter_id: int) -> ShelterProfile | None:
    return db.get(ShelterProfile, shelter_id)


def transition_pending(
    db: Session,
    shelter_id: int,
    target: ShelterStatus,
) -> bool:
    """Change only Pending records; the service owns commit/rollback."""
    if target not in (ShelterStatus.APPROVED, ShelterStatus.REJECTED):
        raise ValueError("Target must be Approved or Rejected.")

    statement = (
        update(ShelterProfile)
        .where(
            ShelterProfile.id == shelter_id,
            ShelterProfile.status == ShelterStatus.PENDING,
        )
        .values(status=target)
        .execution_options(synchronize_session=False)
    )
    result = db.execute(statement)
    return result.rowcount == 1