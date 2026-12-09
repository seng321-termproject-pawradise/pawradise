from sqlalchemy.orm import Session

from app.models.shelter_profile import ShelterProfile
from app.models.user import User
from app.repositories.animal_repository import AnimalRepository
from app.schemas.animal import AnimalOut, NewAnimal


class AnimalService:
    def __init__(self, db: Session) -> None:
        self.repo = AnimalRepository(db)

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
