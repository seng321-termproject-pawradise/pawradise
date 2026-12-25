"""US-09 (FR-12, BR-04): record the physical handover of a Reserved animal.

K35 (OI-01): the Shelter Owner can also cancel the reservation when the handover
will not happen, so the animal does not stay Reserved for ever."""

from sqlalchemy.orm import Session

from app.core.errors import Conflict, Forbidden, NotFound
from app.models import Animal, ShelterProfile, User
from app.models.enums import AnimalStatus, ApplicationStatus
from app.repositories import (
    application_repository,
    handover_repository,
    history_repository,
    user_repository,
)

NOT_RESERVED = "Handover can only be recorded for a Reserved animal."
CANCEL_NOT_RESERVED = "Only the reservation of a Reserved animal can be cancelled."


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

        # A Reserved animal always has exactly one Approved application (BR-02). Without one
        # there is nothing to hand over, and we would not know which adopter to lock (K20).
        approved = handover_repository.find_approved_application(db, animal_id)
        if approved is None:
            raise Conflict(NOT_RESERVED)
        adopter_id = approved.adopter_id
        user_repository.get_for_update(db, adopter_id)
        animal = application_repository.lock_animal(db, animal_id)

        if animal.status != AnimalStatus.RESERVED:
            raise Conflict(NOT_RESERVED)
        approved = handover_repository.find_approved_application(db, animal_id, lock=True)
        # The locked re-read (K21) must still find the adopter we locked first; otherwise the
        # state changed while we waited, and the K20 lock order would not hold.
        if approved is None or approved.adopter_id != adopter_id:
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


def cancel_reservation(db: Session, shelter: ShelterProfile, user: User, animal_id: int) -> Animal:
    """K35 (OI-01): Reserved -> Available; the Approved application becomes Rejected.

    Both changes are recorded in the status history (BR-09). Applications that were
    rejected automatically at the approval stay Rejected; their adopters can apply
    again (K23). Lock order (K20): adopter (users) -> animal -> application. Changing
    the application status makes InnoDB check its users foreign key, so the adopter is
    locked first, as in the approval and the handover."""
    try:
        animal = db.get(Animal, animal_id)
        if animal is None:
            raise NotFound("The animal was not found.")
        if animal.shelter_id != shelter.id:
            raise Forbidden("You can only cancel the reservation of your own animals.")

        approved = handover_repository.find_approved_application(db, animal_id)
        if approved is None:
            raise Conflict(CANCEL_NOT_RESERVED)
        adopter_id = approved.adopter_id
        user_repository.get_for_update(db, adopter_id)
        animal = application_repository.lock_animal(db, animal_id)
        approved = application_repository.lock_application(db, approved.id)

        # Re-check after locking: a handover, withdrawal or ban may have changed the rows
        # while we waited.
        if animal.status != AnimalStatus.RESERVED:
            raise Conflict(CANCEL_NOT_RESERVED)
        if approved.status != ApplicationStatus.APPROVED or approved.adopter_id != adopter_id:
            raise Conflict(CANCEL_NOT_RESERVED)

        history_repository.record_application_change(
            db, approved.id, approved.status, ApplicationStatus.REJECTED, user.id
        )
        approved.status = ApplicationStatus.REJECTED
        history_repository.record_animal_change(
            db, animal.id, animal.status, AnimalStatus.AVAILABLE, user.id
        )
        animal.status = AnimalStatus.AVAILABLE

        db.commit()
        db.refresh(animal)
        return animal
    except Exception:
        db.rollback()
        raise
