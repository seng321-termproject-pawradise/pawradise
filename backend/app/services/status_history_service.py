"""Status history (US-15, FR-21, BR-09).

Writing: every status change is recorded with ``history_repository.record_animal_change``
or ``record_application_change`` in the same transaction as the change itself
(see ``application_service``). History rows are insert-only: the models reject
updates and deletes (A-08).

Reading: ``get_animal_history`` below, used by GET /api/animals/{animalId}/status-history.
"""

from sqlalchemy.orm import Session

from app.core.errors import Forbidden, NotFound
from app.models import Animal, AnimalStatusHistory, User
from app.models.enums import UserRole
from app.repositories import history_repository, shelter_repository


def get_animal_history(db: Session, animal_id: int, user: User) -> list[AnimalStatusHistory]:
    """History of one animal, oldest first. Admins and the animal's Shelter Owner only."""
    animal = db.get(Animal, animal_id)
    if animal is None:
        raise NotFound("The animal was not found.")

    if user.role != UserRole.ADMIN:
        shelter = shelter_repository.get_by_owner(db, user.id)
        if shelter is None or animal.shelter_id != shelter.id:
            raise Forbidden("You can only view the history of your own shelter's animals.")

    return history_repository.list_for_animal(db, animal_id)
