from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.errors import Conflict, Forbidden, NotFound, Unprocessable
from app.models import Animal, Application, ApplicationDocument, ShelterProfile, User
from app.models.enums import AnimalStatus, ApplicationStatus
from app.repositories import application_repository, history_repository, user_repository
from app.schemas.application import NewApplication

ADOPTION_LIMIT = 3  # BR-08
APARTMENT_PERMISSION = "APARTMENT_PERMISSION"  # BR-06


@dataclass
class ApprovalOutcome:
    application: Application
    animal: Animal
    auto_rejected_ids: list[int]


def _get_application(db: Session, application_id: int) -> Application:
    application = application_repository.get_by_id(db, application_id)
    if application is None:
        raise NotFound("The application was not found.")
    return application


def _check_documents(application: Application, animal: Animal) -> None:
    """BR-05, BR-06: a dog adopted into an apartment needs an apartment permission document."""
    needs_permission = application.lives_in_apartment and animal.species.strip().lower() == "dog"
    has_permission = any(doc.type == APARTMENT_PERMISSION for doc in application.documents)
    if needs_permission and not has_permission:
        raise Unprocessable("A mandatory document is missing for this application.")


def _lock_users(db: Session, user_ids: set[int]) -> None:
    for user_id in sorted(user_ids):
        user_repository.get_for_update(db, user_id)


def _set_application_status(db, application, new_status, changed_by) -> None:
    history_repository.record_application_change(
        db, application.id, application.status, new_status, changed_by
    )
    application.status = new_status


def submit(db: Session, user: User, data: NewApplication) -> Application:
    """FR-16 (US-12): an Adopter applies for an Available animal; the application starts Pending."""
    try:
        # K20: users -> animals -> applications. Inserting the application makes InnoDB take
        # shared locks on the adopter and animal rows (foreign keys), so we lock them ourselves
        # first, in the common order. Locking the animal also makes the status check below safe
        # against a concurrent approval or archive of the same animal.
        _lock_users(db, {user.id})
        animal = application_repository.lock_animal(db, data.animal_id)
        if animal is None:
            raise NotFound("The animal was not found.")
        if animal.status != AnimalStatus.AVAILABLE:
            raise Conflict("This animal is not available for adoption.")
        # K23: one Pending application per adopter and animal. Applying again after a
        # Withdrawn or Rejected application is allowed. The adopter's row is locked above,
        # so two simultaneous requests of the same adopter are handled one after the other.
        if application_repository.has_pending_application(db, user.id, animal.id):
            raise Conflict("You already have a pending application for this animal.")

        application = Application(
            adopter_id=user.id,
            animal_id=animal.id,
            lives_in_apartment=data.lives_in_apartment,
            note=data.note,
            status=ApplicationStatus.PENDING,
            documents=[ApplicationDocument(type=doc.type, url=doc.url) for doc in data.documents],
        )
        _check_documents(application, animal)  # BR-05, BR-06: the same rule as at approval

        db.add(application)
        db.flush()  # assigns application.id for the status history
        history_repository.record_application_change(
            db, application.id, None, ApplicationStatus.PENDING, user.id
        )
        db.commit()
        db.refresh(application)
        return application
    except Exception:
        db.rollback()
        raise


def approve(db: Session, shelter: ShelterProfile, user: User, application_id: int) -> ApprovalOutcome:
    """FR-11, FR-19, FR-20 in one transaction. Lock order (K20): adopter -> animal -> application."""
    try:
        application = _get_application(db, application_id)

        # K20: users first. The approval also rejects the other Pending applications of the
        # animal, and every status change on an application makes InnoDB take a shared lock
        # on its adopter's users row (foreign key check). So all of these adopters are locked
        # here, in ascending id order, before the animal; otherwise two concurrent approvals
        # for the same animal deadlock.
        adopter_ids = application_repository.pending_adopter_ids(db, application.animal_id)
        _lock_users(db, adopter_ids | {application.adopter_id})
        animal = application_repository.lock_animal(db, application.animal_id)
        if animal.shelter_id != shelter.id:
            raise Forbidden("You can only manage applications for your own animals.")
        application = application_repository.lock_application(db, application_id)

        # Re-check after locking: another request may have changed the rows meanwhile.
        if application.status != ApplicationStatus.PENDING:
            raise Conflict("Only applications with status Pending can be approved.")
        if animal.status == AnimalStatus.RESERVED:
            raise Conflict("This animal has already been reserved.")
        if animal.status != AnimalStatus.AVAILABLE:
            raise Conflict("This animal is not available for adoption.")

        _check_documents(application, animal)
        if application_repository.count_reserved_or_adopted(db, application.adopter_id) >= ADOPTION_LIMIT:
            raise Unprocessable("The adopter already has three animals in Reserved or Adopted status.")

        _set_application_status(db, application, ApplicationStatus.APPROVED, user.id)
        history_repository.record_animal_change(
            db, animal.id, animal.status, AnimalStatus.RESERVED, user.id
        )
        animal.status = AnimalStatus.RESERVED

        # FR-19, BR-02; A-07: the approving shelter owner is recorded as the responsible user.
        others = application_repository.lock_other_pending_for_animal(db, animal.id, application.id)
        for other in others:
            _set_application_status(db, other, ApplicationStatus.REJECTED, user.id)

        db.commit()
        db.refresh(application)
        db.refresh(animal)
        return ApprovalOutcome(application, animal, [other.id for other in others])
    except Exception:
        db.rollback()
        raise


def reject(db: Session, shelter: ShelterProfile, user: User, application_id: int) -> Application:
    """FR-11: Pending -> Rejected, recorded in the status history (BR-09)."""
    try:
        application = _get_application(db, application_id)
        _lock_users(db, {application.adopter_id})  # K20: users first (see approve)
        animal = application_repository.lock_animal(db, application.animal_id)
        if animal.shelter_id != shelter.id:
            raise Forbidden("You can only manage applications for your own animals.")
        application = application_repository.lock_application(db, application_id)

        if application.status != ApplicationStatus.PENDING:
            raise Conflict("Only applications with status Pending can be rejected.")

        _set_application_status(db, application, ApplicationStatus.REJECTED, user.id)
        db.commit()
        db.refresh(application)
        return application
    except Exception:
        db.rollback()
        raise