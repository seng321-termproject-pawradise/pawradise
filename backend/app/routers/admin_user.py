from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_role
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.admin_user import BanUserResponse
from app.schemas.auth import UserOut
from app.services import admin_user_service as service

router = APIRouter(prefix="/api/admin/users", tags=["Admin"])


@router.post("/{userId}/ban", response_model=BanUserResponse)
def ban_user(
    userId: int,
    admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    user, rejected_ids = service.ban_user(db, userId, admin.id)
    return BanUserResponse(
        user=UserOut.model_validate(user),
        auto_rejected_application_ids=rejected_ids,
    )


@router.post("/{userId}/unban", response_model=UserOut)
def unban_user(
    userId: int,
    admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return service.unban_user(db, userId)

@router.get("", response_model=list[UserOut])
def list_users(
    role: UserRole | None = None,
    admin: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return service.list_users(db, role)