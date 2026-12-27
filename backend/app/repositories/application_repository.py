from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Animal, Application
from app.models.enums import AnimalStatus, ApplicationStatus

# Lock order for every transaction (K20): users -> animals -> applications.
# populate_existing=True reloads a row that the session has already read without a lock,
# so the checks after locking see the latest committed values.


def get_by_id(db: Session, application_id: int) -> Application | None:
    return db.get(Application, application_id)

def list_applications(
    db: Session,
    *,
    adopter_id: int | None = None,
    shelter_id: int | None = None,
    status: ApplicationStatus | None = None,
    animal_id: int | None = None,
) -> list[Application]:
    """Newest first. Pass adopter_id (Adopter view) or shelter_id (Shelter Owner view)."""
    statement = select(Application).order_by(Application.created_at.desc(), Application.id.desc())
    if adopter_id is not None:
        statement = statement.where(Application.adopter_id == adopter_id)
    if shelter_id is not None:
        statement = statement.join(Animal, Animal.id == Application.animal_id).where(
            Animal.shelter_id == shelter_id
        )
    if status is not None:
        statement = statement.where(Application.status == status)
    if animal_id is not None:
        statement = statement.where(Application.animal_id == animal_id)
    return list(db.scalars(statement).all())

def pending_adopter_ids(db: Session, animal_id: int) -> set[int]:
    """Adopters with a Pending application for the animal (plain read, no lock).

    Used to lock their users rows first (K20): changing an application's status makes
    InnoDB check the adopter foreign key and take a shared lock on that users row."""
    statement = select(Application.adopter_id).where(
        Application.animal_id == animal_id,
        Application.status == ApplicationStatus.PENDING,
    )
    return set(db.scalars(statement).all())


def lock_animal(db: Session, animal_id: int) -> Animal | None:
    return db.get(Animal, animal_id, with_for_update=True, populate_existing=True)


def lock_application(db: Session, application_id: int) -> Application | None:
    return db.get(Application, application_id, with_for_update=True, populate_existing=True)


def lock_other_pending_for_animal(db: Session, animal_id: int, exclude_id: int) -> list[Application]:
    """Pending applications for the same animal, locked in ascending id order (K20)."""
    statement = (
        select(Application)
        .where(
            Application.animal_id == animal_id,
            Application.status == ApplicationStatus.PENDING,
            Application.id != exclude_id,
        )
        .order_by(Application.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return list(db.scalars(statement).all())


def lock_pending_for_animal(db: Session, animal_id: int) -> list[Application]:
    """All Pending applications of the animal, locked in ascending id order (K20)."""
    statement = (
        select(Application)
        .where(
            Application.animal_id == animal_id,
            Application.status == ApplicationStatus.PENDING,
        )
        .order_by(Application.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return list(db.scalars(statement).all())


def count_reserved_or_adopted(db: Session, adopter_id: int) -> int:
    """Animals of the adopter that count toward the BR-08 limit (Reserved or Adopted).

    This is a locking read (FOR SHARE). In MySQL (REPEATABLE READ) a plain SELECT reads
    the snapshot taken at the first read of the transaction, i.e. before this request
    waited for the adopter lock, so it would miss an approval committed meanwhile.
    A locking read always sees the latest committed rows."""
    statement = (
        select(func.count(func.distinct(Animal.id)))
        .select_from(Application)
        .join(Animal, Animal.id == Application.animal_id)
        .where(
            Application.adopter_id == adopter_id,
            Application.status == ApplicationStatus.APPROVED,
            Animal.status.in_([AnimalStatus.RESERVED, AnimalStatus.ADOPTED]),
        )
        .with_for_update(read=True)
    )
    return db.scalar(statement) or 0


def has_pending_application(db: Session, adopter_id: int, animal_id: int) -> bool:
    """K23: does the adopter already have a Pending application for this animal?

    A locking read (FOR SHARE, K21): the plain snapshot could miss an application that a
    concurrent request of the same adopter committed while this request waited for the lock.
    """
    statement = (
        select(Application.id)
        .where(
            Application.adopter_id == adopter_id,
            Application.animal_id == animal_id,
            Application.status == ApplicationStatus.PENDING,
        )
        .limit(1)
        .with_for_update(read=True)
    )
    return db.scalar(statement) is not None
