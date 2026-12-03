from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.models import User, UserRole
from app.schemas.status_history import StatusChange
from app.services import status_history_service

router = APIRouter(prefix="/api", tags=["Animals"])

# Read only: there is no endpoint that changes or deletes history records (A-08).


@router.get("/animals/{animal_id}/status-history", response_model=list[StatusChange])
def get_animal_status_history(
    animal_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_role(UserRole.ADMIN, UserRole.SHELTER_OWNER)),
):
    entries = status_history_service.get_animal_history(db, animal_id, user)
    return [StatusChange.from_animal(entry) for entry in entries]
