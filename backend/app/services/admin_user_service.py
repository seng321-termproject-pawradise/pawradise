from sqlalchemy.orm import Session

from app.core.errors import Conflict, Forbidden, NotFound
from app.models.enums import ApplicationStatus, UserRole
from app.models.status_history import ApplicationStatusHistory
from app.models.user import User
from app.repositories import admin_user_repository as repository


def ban_user(
    db: Session, user_id: int, acting_admin_id: int
) -> tuple[User, list[int]]:
    try:
        user = repository.lock_user(db, user_id)
        if user is None:
            raise NotFound("The user was not found.")
        if user.role == UserRole.ADMIN:
            raise Forbidden("Admin accounts cannot be banned.")
        if user.banned:
            raise Conflict("The user is already banned.")

        rejected_ids = []
        if user.role == UserRole.ADOPTER:
            applications = repository.lock_pending_applications(db, user.id)
            for application in applications:
                application.status = ApplicationStatus.REJECTED
                rejected_ids.append(application.id)
                db.add(
                    ApplicationStatusHistory(
                        application_id=application.id,
                        previous_status=ApplicationStatus.PENDING,
                        new_status=ApplicationStatus.REJECTED,
                        changed_by=acting_admin_id,
                    )
                )

        user.banned = True
        db.commit()
        return user, rejected_ids
    except Exception:
        db.rollback()
        raise


def unban_user(db: Session, user_id: int) -> User:
    try:
        user = repository.lock_user(db, user_id)
        if user is None:
            raise NotFound("The user was not found.")
        if not user.banned:
            raise Conflict("The user is not banned.")

        user.banned = False
        db.commit()
        return user
    except Exception:
        db.rollback()
        raise

def list_users(db: Session, role: UserRole | None = None) -> list[User]:
    return repository.list_users(db, role)