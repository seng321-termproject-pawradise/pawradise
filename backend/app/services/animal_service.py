from sqlalchemy.orm import Session

from app.core.deps import load_approved_shelter
from app.core.errors import BadRequest, Conflict, Forbidden, NotFound
from app.models.enums import AnimalStatus, ApplicationStatus, ShelterStatus, UserRole
from app.models.shelter_profile import ShelterProfile
from app.models.user import User
from app.repositories import (
    application_repository,
    history_repository,
    shelter_repository,
    user_repository,
)
from app.repositories.animal_repository import AnimalRepository
from app.schemas.animal import AnimalOut, AnimalUpdate, NewAnimal


class AnimalService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AnimalRepository(db)

    def list_animals(
        self,
        current_user: User,
        *,
        status: AnimalStatus | None = None,
        species: str | None = None,
        min_age: int | None = None,
        max_age: int | None = None,
    ) -> list[AnimalOut]:
        """US-10 (FR-13, FR-14) with the role rules of K22.

        - Adopter: only Available animals (the public catalogue).
        - Shelter Owner: only the animals of their own, Approved shelter; all statuses
          unless a status is given.
        - Admin: all animals; all statuses unless a status is given.
        """
        if min_age is not None and max_age is not None and min_age > max_age:
            raise BadRequest("minAge cannot be greater than maxAge.")

        shelter_id = None
        if current_user.role == UserRole.ADOPTER:
            if status not in (None, AnimalStatus.AVAILABLE):
                raise Forbidden("Adopters can only list Available animals.")
            status = AnimalStatus.AVAILABLE
        elif current_user.role == UserRole.SHELTER_OWNER:
            shelter_id = load_approved_shelter(self.db, current_user).id

        animals = self.repo.list_animals(
            shelter_id=shelter_id,
            status=status,
            species=species,
            min_age=min_age,
            max_age=max_age,
        )
        return [AnimalOut.model_validate(animal) for animal in animals]

    def get_animal(self, animal_id: int) -> AnimalOut:
        """US-11 (FR-15): any authenticated user, any status (K22)."""
        animal = self.repo.get_animal_by_id(animal_id)
        if animal is None:
            raise NotFound("Animal not found.")
        return AnimalOut.model_validate(animal)

    def create_animal(
        self, current_user: User, shelter: ShelterProfile, payload: NewAnimal
    ) -> AnimalOut:
        animal = self.repo.create_animal(
            shelter_id=shelter.id,
            created_by_user_id=current_user.id,
            name=payload.name,
            species=payload.species,
            breed=payload.breed,
            age_years=payload.age_years,
            gender=payload.gender,
            description=payload.description,
            image_urls=payload.image_urls,
        )
        return AnimalOut.model_validate(animal)

    def update_animal(
        self,
        current_user: User,
        shelter: ShelterProfile,
        animal_id: int,
        payload: AnimalUpdate,
    ) -> AnimalOut:
        animal = self.repo.get_animal_by_id(animal_id)
        if animal is None:
            raise NotFound("Animal not found.")
        if animal.shelter_id != shelter.id:
            raise Forbidden("You do not own this animal listing.")

        updated = self.repo.update_animal(
            animal,
            name=payload.name,
            species=payload.species,
            breed=payload.breed,
            age_years=payload.age_years,
            gender=payload.gender,
            description=payload.description,
            image_urls=payload.image_urls,
        )
        return AnimalOut.model_validate(updated)

    def archive_animal(self, current_user: User, animal_id: int) -> AnimalOut:
        # K20: users first. Archiving rejects the Pending applications of the animal, so their
        # adopters are locked before the animal, like in approve.
        for adopter_id in sorted(application_repository.pending_adopter_ids(self.db, animal_id)):
            user_repository.get_for_update(self.db, adopter_id)
        animal = application_repository.lock_animal(self.db, animal_id)
        if animal is None:
            raise NotFound("Animal not found.")

        if current_user.role == UserRole.SHELTER_OWNER:
            shelter = shelter_repository.get_by_owner(self.db, current_user.id)
            if shelter is None or shelter.status != ShelterStatus.APPROVED:
                raise Forbidden("Shelter profile must be Approved before archiving listings (K2).")
            if animal.shelter_id != shelter.id:
                raise Forbidden("You do not own this animal listing.")
        elif current_user.role != UserRole.ADMIN:
            raise Forbidden("Only the owning Shelter Owner or an Admin can archive listings.")

        if animal.status != AnimalStatus.AVAILABLE:
            raise Conflict("Only Available animal listings can be archived.")

        # An archived animal can never be adopted, so its Pending applications are rejected
        # in the same transaction (section 9.2 of the architecture document).
        for application in application_repository.lock_pending_for_animal(self.db, animal.id):
            history_repository.record_application_change(
                self.db, application.id, application.status,
                ApplicationStatus.REJECTED, current_user.id,
            )
            application.status = ApplicationStatus.REJECTED

        archived = self.repo.archive_animal(animal, changed_by_user_id=current_user.id)
        return AnimalOut.model_validate(archived)
