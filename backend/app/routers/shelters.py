from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.models import User
from app.models.enums import UserRole
from app.schemas.admin_shelter import ShelterResponse
from app.schemas.shelter import ShelterCreate, ShelterUpdate
from app.services import shelter_service as service

router = APIRouter(prefix="/api/shelters", tags=["Shelters"])

shelter_owner = require_role(UserRole.SHELTER_OWNER)


@router.post("", response_model=ShelterResponse, status_code=status.HTTP_201_CREATED)
def create_shelter_profile(
    data: ShelterCreate,
    owner: User = Depends(shelter_owner),
    db: Session = Depends(get_db),
):
    return service.create_profile(db, owner, data)


@router.get("/me", response_model=ShelterResponse)
def get_my_shelter_profile(
    owner: User = Depends(shelter_owner),
    db: Session = Depends(get_db),
):
    return service.get_my_profile(db, owner)


@router.patch("/me", response_model=ShelterResponse)
def update_my_shelter_profile(
    data: ShelterUpdate,
    owner: User = Depends(shelter_owner),
    db: Session = Depends(get_db),
):
    return service.update_my_profile(db, owner, data)
