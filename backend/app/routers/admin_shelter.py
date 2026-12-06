from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.models.enums import ShelterStatus, UserRole
from app.schemas.admin_shelter import ShelterResponse
from app.services import admin_shelter_service as service

router = APIRouter(
    prefix="/api/admin/shelters",
    tags=["Admin"],
    dependencies=[Depends(require_role(UserRole.ADMIN))],
)


@router.get("/requests", response_model=list[ShelterResponse])
def list_requests(
    status: ShelterStatus = ShelterStatus.PENDING,
    db: Session = Depends(get_db),
):
    return service.list_requests(db, status)


@router.post("/{shelterId}/approve", response_model=ShelterResponse)
def approve_shelter(
    shelterId: int,
    db: Session = Depends(get_db),
):
    return service.decide(db, shelterId, ShelterStatus.APPROVED)


@router.post("/{shelterId}/reject", response_model=ShelterResponse)
def reject_shelter(
    shelterId: int,
    db: Session = Depends(get_db),
):
    return service.decide(db, shelterId, ShelterStatus.REJECTED)