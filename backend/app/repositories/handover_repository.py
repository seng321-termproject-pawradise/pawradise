from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Application
from app.models.enums import ApplicationStatus


def find_approved_application(
    db: Session, animal_id: int, *, lock: bool = False
) -> Application | None:
    """The Approved application of the animal (BR-02 allows only one).

    lock=True is a locking read (FOR SHARE, K21): after the locks of K20 are taken it
    returns the latest committed row instead of an older MySQL snapshot."""
    statement = select(Application).where(
        Application.animal_id == animal_id,
        Application.status == ApplicationStatus.APPROVED,
    )
    if lock:
        statement = statement.with_for_update(read=True).execution_options(populate_existing=True)
    return db.scalars(statement).first()
