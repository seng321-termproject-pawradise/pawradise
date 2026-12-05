from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.animal import Animal
from app.models.enums import AnimalStatus, ShelterStatus, UserRole
from app.models.user import User
from app.repositories.animal_repository import AnimalRepository
from app.schemas.animal import AnimalResponse, AnimalUpdate, NewAnimal


class AnimalService:
    def __init__(self, db: Session) -> None:
        self.repo = AnimalRepository(db)

    def create_animal(self, current_user: User, payload: NewAnimal) -> AnimalResponse:
        if current_user.role != UserRole.SHELTER_OWNER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "status": 403,
                    "error": "Forbidden",
                    "message": "Only Shelter Owners can create animal listings.",
                },
            )

        shelter = self.repo.get_shelter_by_owner(current_user.id)
        if shelter is None or shelter.status != ShelterStatus.APPROVED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "status": 403,
                    "error": "Forbidden",
                    "message": "Shelter profile must be Approved before creating animal listings (K2).",
                },
            )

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

        return self._to_response(animal)

    def update_animal(
        self, current_user: User, animal_id: int, payload: AnimalUpdate
    ) -> AnimalResponse:
        if current_user.role != UserRole.SHELTER_OWNER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "status": 403,
                    "error": "Forbidden",
                    "message": "Only Shelter Owners can update animal listings.",
                },
            )

        shelter = self.repo.get_shelter_by_owner(current_user.id)
        if shelter is None or shelter.status != ShelterStatus.APPROVED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "status": 403,
                    "error": "Forbidden",
                    "message": "Shelter profile must be Approved before updating animal listings (K2).",
                },
            )

        animal = self.repo.get_animal_by_id(animal_id)
        if animal is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"status": 404, "error": "Not Found", "message": "Animal not found."},
            )

        if animal.shelter_id != shelter.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "status": 403,
                    "error": "Forbidden",
                    "message": "You do not own this animal listing.",
                },
            )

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
        return self._to_response(updated)

    def archive_animal(self, current_user: User, animal_id: int) -> AnimalResponse:
        animal = self.repo.get_animal_by_id(animal_id, for_update=True)
        if animal is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"status": 404, "error": "Not Found", "message": "Animal not found."},
            )

        if current_user.role == UserRole.SHELTER_OWNER:
            shelter = self.repo.get_shelter_by_owner(current_user.id)
            if shelter is None or shelter.status != ShelterStatus.APPROVED:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail={
                        "status": 403,
                        "error": "Forbidden",
                        "message": "Shelter profile must be Approved before archiving listings (K2).",
                    },
                )
            if animal.shelter_id != shelter.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail={
                        "status": 403,
                        "error": "Forbidden",
                        "message": "You do not own this animal listing.",
                    },
                )
        elif current_user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "status": 403,
                    "error": "Forbidden",
                    "message": "Only the owning Shelter Owner or an Admin can archive listings.",
                },
            )

        if animal.status != AnimalStatus.AVAILABLE:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "status": 409,
                    "error": "Conflict",
                    "message": "Only Available animal listings can be archived.",
                },
            )

        archived = self.repo.archive_animal(animal, changed_by_user_id=current_user.id)
        return self._to_response(archived)

    def _to_response(self, animal: Animal) -> AnimalResponse:
        return AnimalResponse(
            id=animal.id,
            shelter_id=animal.shelter_id,
            owner_adopter_id=animal.owner_adopter_id,
            name=animal.name,
            species=animal.species,
            breed=animal.breed,
            age_years=animal.age_years,
            gender=animal.gender,
            description=animal.description,
            image_urls=[img.url for img in animal.images],
            status=animal.status,
            created_at=animal.created_at,
            updated_at=animal.updated_at,
        )
