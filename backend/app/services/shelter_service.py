from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound
from app.models import ShelterProfile, User
from app.repositories import shelter_repository as repository
from app.schemas.shelter import ShelterCreate, ShelterUpdate

ALREADY_EXISTS = "A shelter profile already exists for this account."
NO_PROFILE = "You have not created a shelter profile yet."


def _is_duplicate_owner(error: IntegrityError) -> bool:
    """True if the error comes from the unique constraint on shelter_profiles.owner_user_id.
    SQLite names it "shelter_profiles.owner_user_id"; MySQL names the key "owner_user_id"."""
    message = str(error.orig)
    return "shelter_profiles.owner_user_id" in message or "key 'owner_user_id'" in message


def create_profile(db: Session, owner: User, data: ShelterCreate) -> ShelterProfile:
    """US-02 (FR-03): one profile per Shelter Owner; a Rejected shelter cannot apply again (K3)."""
    if repository.get_by_owner(db, owner.id) is not None:
        raise Conflict(ALREADY_EXISTS)
    try:
        shelter = repository.create(db, owner.id, data.model_dump())
        db.commit()
    except IntegrityError as error:
        db.rollback()
        # Two requests at the same time: the unique owner_user_id column lets only one through.
        # Any other constraint violation is a real error and is raised as it is.
        if _is_duplicate_owner(error):
            raise Conflict(ALREADY_EXISTS) from None
        raise
    db.refresh(shelter)
    return shelter


def get_my_profile(db: Session, owner: User) -> ShelterProfile:
    """US-06 (FR-07): the profile of the logged-in Shelter Owner, with its status."""
    shelter = repository.get_by_owner(db, owner.id)
    if shelter is None:
        raise NotFound(NO_PROFILE)
    return shelter


def update_my_profile(db: Session, owner: User, data: ShelterUpdate) -> ShelterProfile:
    """US-06 (FR-07): updates only the sent fields; the registration status is not changeable."""
    shelter = get_my_profile(db, owner)
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        return shelter
    repository.update(db, shelter, changes)
    db.commit()
    db.refresh(shelter)
    return shelter
