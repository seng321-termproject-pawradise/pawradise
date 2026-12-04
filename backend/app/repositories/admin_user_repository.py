from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.enums import ApplicationStatus
from app.models.user import User


def lock_user(db: Session, user_id: int) -> User | None:
    statement = (
        select(User)
        .where(User.id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return db.scalar(statement)


def lock_pending_applications(
    db: Session, adopter_id: int
) -> list[Application]:
    statement = (
        select(Application)
        .where(
            Application.adopter_id == adopter_id,
            Application.status == ApplicationStatus.PENDING,
        )
        .order_by(Application.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return list(db.scalars(statement).all())