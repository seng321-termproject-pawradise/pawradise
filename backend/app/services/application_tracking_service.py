"""US-13, US-14 (FR-10, FR-17, FR-18): application list, detail and withdrawal."""

from sqlalchemy.orm import Session

from app.core.deps import load_approved_shelter
from app.core.errors import Conflict, Forbidden, NotFound
from app.models import Animal, Application, User
from app.models.enums import ApplicationStatus, UserRole
from app.repositories import application_repository, history_repository, user_repository
from app.schemas.application import ApplicationDetailOut, ApplicationOut, StatusChangeOut

NOT_FOUND = "The application was not found."
NOT_YOURS = "You do not have permission to view this application."


def _get_application(db: Session, application_id: int) -> Application:
    application = application_repository.get_by_id(db, application_id)
    if application is None:
        raise NotFound(NOT_FOUND)
    return application


def _check_can_view(db: Session, user: User, application: Application) -> None:
    """Adopters see only their own applications; Shelter Owners only those for the animals of
    their own approved shelter (K2)."""
    if user.role == UserRole.ADOPTER:
        if application.adopter_id != user.id:
            raise Forbidden(NOT_YOURS)
        return
    shelter = load_approved_shelter(db, user)
    animal = db.get(Animal, application.animal_id)
    if animal is None or animal.shelter_id != shelter.id:
        raise Forbidden(NOT_YOURS)


def list_applications(
    db: Session,
    user: User,
    status: ApplicationStatus | None = None,
    animal_id: int | None = None,
) -> list[Application]:
    """listApplications. FR-17: an Adopter sees their own applications. FR-10: a Shelter Owner
    sees the applications for the animals of their own approved shelter (K2)."""
    if user.role == UserRole.ADOPTER:
        return application_repository.list_applications(
            db, adopter_id=user.id, status=status, animal_id=animal_id
        )
    shelter = load_approved_shelter(db, user)
    return application_repository.list_applications(
        db, shelter_id=shelter.id, status=status, animal_id=animal_id
    )


def get_detail(db: Session, user: User, application_id: int) -> ApplicationDetailOut:
    """getApplication: one application with its full status history (FR-17, BR-09)."""
    application = _get_application(db, application_id)
    _check_can_view(db, user, application)
    history = history_repository.list_application_history(db, application.id)
    return ApplicationDetailOut(
        **ApplicationOut.model_validate(application).model_dump(),
        status_history=[
            StatusChangeOut(
                id=change.id,
                entity_id=change.application_id,
                previous_status=change.previous_status,
                new_status=change.new_status,
                changed_by=change.changed_by,
                changed_at=change.changed_at,
            )
            for change in history
        ],
    )


def withdraw(db: Session, adopter: User, application_id: int) -> Application:
    """FR-18, BR-03: Pending -> Withdrawn, only for the Adopter's own application,
    recorded in the status history (BR-09)."""
    try:
        application = _get_application(db, application_id)
        if application.adopter_id != adopter.id:
            raise Forbidden("You can only withdraw your own applications.")

        # K20: users first, then the application (no animal row changes here).
        # The status change makes InnoDB take a shared lock on the adopter's users row,
        # so it is locked first, like in approve and reject.
        user_repository.get_for_update(db, adopter.id)
        # K21: re-read the application with a locking read; a plain read could be stale
        # if the shelter approved or rejected it at the same time.
        application = application_repository.lock_application(db, application_id)
        if application.status != ApplicationStatus.PENDING:
            raise Conflict("Only applications with status Pending can be withdrawn.")

        history_repository.record_application_change(
            db, application.id, application.status, ApplicationStatus.WITHDRAWN, adopter.id
        )
        application.status = ApplicationStatus.WITHDRAWN
        db.commit()
        db.refresh(application)
        return application
    except Exception:
        db.rollback()
        raise
