from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_approved_shelter
from app.models import ShelterProfile, User
from app.schemas.animal import AnimalOut
from app.services import handover_service

router = APIRouter(prefix="/api/animals", tags=["Animals"])

AnimalId = Annotated[int, Path(alias="animalId")]


@router.post("/{animalId}/handover", response_model=AnimalOut)
def record_handover(
    animal_id: AnimalId,
    shelter: ShelterProfile = Depends(require_approved_shelter),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """FR-12: Reserved -> Adopted for an animal of the owner's approved shelter (K2)."""
    return handover_service.record_handover(db, shelter, user, animal_id)


@router.post("/{animalId}/cancel-reservation", response_model=AnimalOut)
def cancel_reservation(
    animal_id: AnimalId,
    shelter: ShelterProfile = Depends(require_approved_shelter),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """K35 (OI-01): Reserved -> Available; the Approved application becomes Rejected."""
    return handover_service.cancel_reservation(db, shelter, user, animal_id)
