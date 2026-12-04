from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Animal, Application
from app.models.enums import AnimalStatus, ApplicationStatus

# Lock order for every transaction (K20): users -> animals -> applications.
# populate_existing=True reloads a row that the session has already read without a lock,
# so the checks after locking see the latest committed values.


def get_by_id(db: Session, application_id: int) -> Application | None:
    return db.get(Application, application_id)


def lock_animal(db: Session, animal_id: int) -> Animal | None:
    return db.get(Animal, animal_id, with_for_update=True, populate_existing=True)


def lock_application(db: Session, application_id: int) -> Application | None:
    return db.get(Application, application_id, with_for_update=True, populate_existing=True)


def lock_other_pending_for_animal(db: Session, animal_id: int, exclude_id: int) -> list[Application]:
    """Pending applications for the same animal, locked in ascending id order (K20)."""
    statement = (
        select(Application)
        .where(
            Application.animal_id == animal_id,
            Application.status == ApplicationStatus.PENDING,
            Application.id != exclude_id,
        )
        .order_by(Application.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return list(db.scalars(statement).all())


def count_reserved_or_adopted(db: Session, adopter_id: int) -> int:
    """Animals of the adopter that count toward the BR-08 limit (Reserved or Adopted)."""
    statement = (
        select(func.count(func.distinct(Animal.id)))
        .select_from(Application)
        .join(Animal, Animal.id == Application.animal_id)
        .where(
            Application.adopter_id == adopter_id,
            Application.status == ApplicationStatus.APPROVED,
            Animal.status.in_([AnimalStatus.RESERVED, AnimalStatus.ADOPTED]),
        )
    )
    return db.scalar(statement) or 0