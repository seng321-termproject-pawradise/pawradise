from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.models import User
from app.models.enums import UserRole
from app.schemas.status_history import StatusChange
from app.services import status_history_service

router = APIRouter(prefix="/api/animals", tags=["Animals"])

AnimalId = Annotated[int, Path(alias="animalId")]

# Read only: there is no endpoint that changes or deletes history records (A-08).


@router.get("/{animalId}/status-history", response_model=list[StatusChange])
def get_animal_status_history(
    animal_id: AnimalId,
    user: User = Depends(require_role(UserRole.ADMIN, UserRole.SHELTER_OWNER)),
    db: Session = Depends(get_db),
):
    """FR-21: every status change of the animal, oldest first (Admin or the animal's owner)."""
    entries = status_history_service.get_animal_history(db, animal_id, user)
    return [StatusChange.from_animal(entry) for entry in entries]
