from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AnimalStatusHistory, ApplicationStatusHistory
from app.models.enums import AnimalStatus, ApplicationStatus

# BR-09: every status change is recorded. History rows are insert-only.


def record_application_change(
    db: Session,
    application_id: int,
    previous: ApplicationStatus | None,
    new: ApplicationStatus,
    changed_by: int,
) -> None:
    db.add(
        ApplicationStatusHistory(
            application_id=application_id,
            previous_status=previous,
            new_status=new,
            changed_by=changed_by,
        )
    )


def record_animal_change(
    db: Session,
    animal_id: int,
    previous: AnimalStatus | None,
    new: AnimalStatus,
    changed_by: int,
) -> None:
    db.add(
        AnimalStatusHistory(
            animal_id=animal_id,
            previous_status=previous,
            new_status=new,
            changed_by=changed_by,
        )
    )


def list_application_history(db: Session, application_id: int) -> list[ApplicationStatusHistory]:
    """Oldest first, so the history reads in the order the changes happened."""
    statement = (
        select(ApplicationStatusHistory)
        .where(ApplicationStatusHistory.application_id == application_id)
        .order_by(ApplicationStatusHistory.changed_at, ApplicationStatusHistory.id)
    )
    return list(db.scalars(statement).all())


# US-15 (FR-21): history of an animal, oldest first (id breaks ties within one second).


def list_for_animal(db: Session, animal_id: int) -> list[AnimalStatusHistory]:
    query = (
        select(AnimalStatusHistory)
        .where(AnimalStatusHistory.animal_id == animal_id)
        .order_by(AnimalStatusHistory.changed_at, AnimalStatusHistory.id)
    )
    return list(db.scalars(query))
