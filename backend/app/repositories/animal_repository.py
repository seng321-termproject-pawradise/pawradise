from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.animal import Animal, AnimalImage
from app.models.enums import AnimalStatus
from app.models.shelter_profile import ShelterProfile
from app.models.status_history import AnimalStatusHistory


class AnimalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_shelter_by_owner(self, owner_user_id: int) -> ShelterProfile | None:
        stmt = select(ShelterProfile).where(ShelterProfile.owner_user_id == owner_user_id)
        return self.db.scalar(stmt)

    def create_animal(
        self,
        *,
        shelter_id: int,
        created_by_user_id: int,
        name: str,
        species: str,
        breed: str,
        age_years: int,
        gender: str,
        description: str | None,
        image_urls: list[str],
    ) -> Animal:
        animal = Animal(
            shelter_id=shelter_id,
            owner_adopter_id=None,
            name=name,
            species=species,
            breed=breed,
            age_years=age_years,
            gender=gender,
            description=description,
            status=AnimalStatus.AVAILABLE,
        )
        self.db.add(animal)
        self.db.flush()

        for url in image_urls:
            self.db.add(AnimalImage(animal_id=animal.id, url=url))

        self.db.add(
            AnimalStatusHistory(
                animal_id=animal.id,
                previous_status=None,
                new_status=AnimalStatus.AVAILABLE,
                changed_by=created_by_user_id,
            )
        )
        self.db.commit()
        self.db.refresh(animal)
        return animal
