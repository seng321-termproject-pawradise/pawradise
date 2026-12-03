from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Animal,
    AnimalStatus,
    AnimalStatusHistory,
    ApplicationStatus,
    ApplicationStatusHistory,
    ShelterProfile,
)


def add_animal_change(
    db: Session,
    *,
    animal_id: int,
    previous_status: AnimalStatus | None,
    new_status: AnimalStatus,
    changed_by: int,
) -> AnimalStatusHistory:
    # No commit here: the entry is saved in the caller's transaction (BR-09).
    entry = AnimalStatusHistory(
        animal_id=animal_id,
        previous_status=previous_status,
        new_status=new_status,
        changed_by=changed_by,
    )
    db.add(entry)
    return entry


def add_application_change(
    db: Session,
    *,
    application_id: int,
    previous_status: ApplicationStatus | None,
    new_status: ApplicationStatus,
    changed_by: int,
) -> ApplicationStatusHistory:
    entry = ApplicationStatusHistory(
        application_id=application_id,
        previous_status=previous_status,
        new_status=new_status,
        changed_by=changed_by,
    )
    db.add(entry)
    return entry


def list_for_animal(db: Session, animal_id: int) -> list[AnimalStatusHistory]:
    query = (
        select(AnimalStatusHistory)
        .where(AnimalStatusHistory.animal_id == animal_id)
        .order_by(AnimalStatusHistory.changed_at, AnimalStatusHistory.id)
    )
    return list(db.scalars(query))


def list_for_application(db: Session, application_id: int) -> list[ApplicationStatusHistory]:
    query = (
        select(ApplicationStatusHistory)
        .where(ApplicationStatusHistory.application_id == application_id)
        .order_by(ApplicationStatusHistory.changed_at, ApplicationStatusHistory.id)
    )
    return list(db.scalars(query))


def get_animal(db: Session, animal_id: int) -> Animal | None:
    return db.get(Animal, animal_id)


def get_shelter(db: Session, shelter_id: int) -> ShelterProfile | None:
    return db.get(ShelterProfile, shelter_id)
