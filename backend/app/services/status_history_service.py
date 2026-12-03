"""Status history (US-15, FR-21, BR-09).

Every status change of an animal or an application must go through
``set_animal_status`` or ``set_application_status``. These functions change the
status and record the change in the same transaction. They do not commit:
the caller commits once, so the status change and its history entry are saved
together or not at all.

Example (inside another service):

    status_history_service.set_animal_status(db, animal, AnimalStatus.RESERVED, user.id)
    status_history_service.set_application_status(db, application, ApplicationStatus.APPROVED, user.id)
    db.commit()

For a new record, add it to the session and call the function with its first
status; ``previousStatus`` is then stored as null.
"""

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.core.errors import Forbidden, NotFound
from app.models import (
    Animal,
    AnimalStatus,
    AnimalStatusHistory,
    Application,
    ApplicationStatus,
    ApplicationStatusHistory,
    User,
    UserRole,
)
from app.repositories import status_history_repository


def _is_new(record) -> bool:
    """True if the record has not been saved to the database yet."""
    return not inspect(record).persistent


def set_animal_status(
    db: Session, animal: Animal, new_status: AnimalStatus, changed_by: int
) -> AnimalStatusHistory:
    previous_status = None if _is_new(animal) else animal.status
    animal.status = new_status
    db.add(animal)
    db.flush()  # assigns animal.id for new records
    return status_history_repository.add_animal_change(
        db,
        animal_id=animal.id,
        previous_status=previous_status,
        new_status=new_status,
        changed_by=changed_by,
    )


def set_application_status(
    db: Session, application: Application, new_status: ApplicationStatus, changed_by: int
) -> ApplicationStatusHistory:
    previous_status = None if _is_new(application) else application.status
    application.status = new_status
    db.add(application)
    db.flush()
    return status_history_repository.add_application_change(
        db,
        application_id=application.id,
        previous_status=previous_status,
        new_status=new_status,
        changed_by=changed_by,
    )


def get_animal_history(db: Session, animal_id: int, user: User) -> list[AnimalStatusHistory]:
    """History of one animal, oldest first. Admins and the animal's Shelter Owner only."""
    animal = status_history_repository.get_animal(db, animal_id)
    if animal is None:
        raise NotFound("Animal not found.")

    if user.role != UserRole.ADMIN:
        shelter = status_history_repository.get_shelter(db, animal.shelter_id)
        if shelter is None or shelter.owner_user_id != user.id:
            raise Forbidden("You can only view the history of your own shelter's animals.")

    return status_history_repository.list_for_animal(db, animal_id)
