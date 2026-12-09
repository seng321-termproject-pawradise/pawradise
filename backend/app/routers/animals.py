from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_approved_shelter, require_role
from app.models.enums import UserRole
from app.models.shelter_profile import ShelterProfile
from app.models.user import User
from app.schemas.animal import AnimalOut, NewAnimal
from app.services.animal_service import AnimalService

router = APIRouter(prefix="/api/animals", tags=["Animals"])


@router.post("", response_model=AnimalOut, status_code=status.HTTP_201_CREATED)
def create_animal(
    payload: NewAnimal,
    current_user: User = Depends(require_role(UserRole.SHELTER_OWNER)),
    shelter: ShelterProfile = Depends(require_approved_shelter),
    db: Session = Depends(get_db),
) -> AnimalOut:
    return AnimalService(db).create_animal(
        current_user=current_user, shelter=shelter, payload=payload
    )
