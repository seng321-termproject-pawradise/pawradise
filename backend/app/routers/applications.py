from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import (
    get_current_user,
    load_approved_shelter,
    require_approved_shelter,
    require_role,
)
from app.models import ShelterProfile, User
from app.models.enums import ApplicationStatus, UserRole
from app.repositories import application_repository
from app.schemas.application import (
    ApplicationDetailOut,
    ApplicationOut,
    ApprovalResult,
    NewApplication,
)
from app.services import application_service, application_tracking_service

router = APIRouter(prefix="/api/applications", tags=["Applications"])

ApplicationId = Annotated[int, Path(alias="applicationId")]


@router.post("", response_model=ApplicationOut, status_code=201)
def submit_application(
    data: NewApplication,
    user: User = Depends(require_role(UserRole.ADOPTER)),
    db: Session = Depends(get_db),
):
    """FR-16: an Adopter submits an application. Banned users get 403 from get_current_user (BR-07)."""
    return application_service.submit(db, user, data)


@router.get("", response_model=list[ApplicationOut])
def list_applications(
    status: ApplicationStatus | None = None,
    animal_id: int | None = Query(default=None, alias="animalId"),
    user: User = Depends(require_role(UserRole.ADOPTER, UserRole.SHELTER_OWNER)),
    db: Session = Depends(get_db),
):
    """FR-17: an Adopter sees their own applications. FR-10: a Shelter Owner sees the
    applications for the animals of their own shelter (approved shelters only, K2)."""
    if user.role == UserRole.ADOPTER:
        return application_repository.list_applications(
            db, adopter_id=user.id, status=status, animal_id=animal_id
        )
    shelter = load_approved_shelter(db, user)
    return application_repository.list_applications(
        db, shelter_id=shelter.id, status=status, animal_id=animal_id
    )


@router.post(
    "/{applicationId}/approve", response_model=ApprovalResult, tags=["Application Approval"]
)
def approve_application(
    application_id: ApplicationId,
    shelter: ShelterProfile = Depends(require_approved_shelter),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    outcome = application_service.approve(db, shelter, user, application_id)
    return ApprovalResult(
        application=ApplicationOut.model_validate(outcome.application),
        animal=outcome.animal,
        auto_rejected_application_ids=outcome.auto_rejected_ids,
    )


@router.post(
    "/{applicationId}/reject", response_model=ApplicationOut, tags=["Application Approval"]
)
def reject_application(
    application_id: ApplicationId,
    shelter: ShelterProfile = Depends(require_approved_shelter),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return application_service.reject(db, shelter, user, application_id)


@router.get("/{applicationId}", response_model=ApplicationDetailOut)
def get_application(
    application_id: ApplicationId,
    user: User = Depends(require_role(UserRole.ADOPTER, UserRole.SHELTER_OWNER)),
    db: Session = Depends(get_db),
):
    """US-13 (FR-17): one application with its full status history."""
    return application_tracking_service.get_detail(db, user, application_id)


@router.post("/{applicationId}/withdraw", response_model=ApplicationOut)
def withdraw_application(
    application_id: ApplicationId,
    adopter: User = Depends(require_role(UserRole.ADOPTER)),
    db: Session = Depends(get_db),
):
    """US-13 (FR-18): the Adopter withdraws a Pending application (BR-03)."""
    return application_tracking_service.withdraw(db, adopter, application_id)
