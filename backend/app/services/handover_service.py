"""US-09 (FR-12, BR-04): record the physical handover of a Reserved animal."""

from sqlalchemy.orm import Session

from app.core.errors import Conflict, Forbidden, NotFound
from app.models import Animal, ShelterProfile, User
from app.models.enums import AnimalStatus
from app.repositories import (
    application_repository,
    handover_repository,
    history_repository,
    user_repository,
)

NOT_RESERVED = "Handover can only be recorded for a Reserved animal."


def record_handover(db: Session, shelter: ShelterProfile, user: User, animal_id: int) -> Animal:
    """Reserved -> Adopted; the adopter of the Approved application becomes the owner.

    Lock order (K20): adopter (users) -> animal. Setting owner_adopter_id makes InnoDB
    check the users foreign key and take a shared lock on the adopter row, so the
    adopter is locked first, as in the approval. Re-checks after locking use locking
    reads (K21)."""
    try:
        animal = db.get(Animal, animal_id)
        if animal is None:
            raise NotFound("The animal was not found.")
        if animal.shelter_id != shelter.id:
            raise Forbidden("You can only record the handover of your own animals.")

        approved = handover_repository.find_approved_application(db, animal_id)
        if approved is not None:
            user_repository.get_for_update(db, approved.adopter_id)
        animal = application_repository.lock_animal(db, animal_id)

        if animal.status != AnimalStatus.RESERVED:
            raise Conflict(NOT_RESERVED)
        approved = handover_repository.find_approved_application(db, animal_id, lock=True)
        if approved is None:
            raise Conflict(NOT_RESERVED)

        history_repository.record_animal_change(
            db, animal.id, animal.status, AnimalStatus.ADOPTED, user.id
        )
        animal.status = AnimalStatus.ADOPTED
        animal.owner_adopter_id = approved.adopter_id

        db.commit()
        db.refresh(animal)
        return animal
    except Exception:
        db.rollback()
        raise
