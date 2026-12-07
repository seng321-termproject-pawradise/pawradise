from sqlalchemy.orm import Session

from app.models import AnimalStatusHistory, ApplicationStatusHistory
from app.models.enums import AnimalStatus, ApplicationStatus

# BR-09: every status change is recorded. History rows are insert-only.


def record_application_change(
    db: Session,
    application_id: int,
    previous: ApplicationStatus | None,
    new: ApplicationStatus,
    changed_by: int,
) -> None:
    db.add(
        ApplicationStatusHistory(
            application_id=application_id,
            previous_status=previous,
            new_status=new,
            changed_by=changed_by,
        )
    )


def record_animal_change(
    db: Session,
    animal_id: int,
    previous: AnimalStatus | None,
    new: AnimalStatus,
    changed_by: int,
) -> None:
    db.add(
        AnimalStatusHistory(
            animal_id=animal_id,
            previous_status=previous,
            new_status=new,
            changed_by=changed_by,
        )
    )