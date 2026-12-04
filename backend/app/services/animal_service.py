from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.enums import ShelterStatus, UserRole
from app.models.user import User
from app.repositories.animal_repository import AnimalRepository
from app.schemas.animal import AnimalResponse, NewAnimal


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
