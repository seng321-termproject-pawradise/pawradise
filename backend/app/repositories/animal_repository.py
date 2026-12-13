from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.animal import Animal, AnimalImage
from app.models.enums import AnimalStatus
from app.models.shelter_profile import ShelterProfile
from app.models.status_history import AnimalStatusHistory


class AnimalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_animal_by_id(self, animal_id: int, *, for_update: bool = False) -> Animal | None:
        stmt = select(Animal).where(Animal.id == animal_id)
        if for_update:
            stmt = stmt.with_for_update()
        return self.db.scalar(stmt)

    def list_animals(
        self,
        *,
        shelter_id: int | None = None,
        status: AnimalStatus | None = None,
        species: str | None = None,
        min_age: int | None = None,
        max_age: int | None = None,
    ) -> list[Animal]:
        """US-10: every filter is optional; None means "do not filter"."""
        stmt = select(Animal).options(selectinload(Animal.images))
        if shelter_id is not None:
            stmt = stmt.where(Animal.shelter_id == shelter_id)
        if status is not None:
            stmt = stmt.where(Animal.status == status)
        if species:
            stmt = stmt.where(func.lower(Animal.species) == species.strip().lower())
        if min_age is not None:
            stmt = stmt.where(Animal.age_years >= min_age)
        if max_age is not None:
            stmt = stmt.where(Animal.age_years <= max_age)
        stmt = stmt.order_by(Animal.created_at.desc(), Animal.id.desc())
        return list(self.db.scalars(stmt))

    def update_animal(
        self,
        animal: Animal,
        *,
        name: str | None = None,
        species: str | None = None,
        breed: str | None = None,
        age_years: int | None = None,
        gender: str | None = None,
        description: str | None = None,
        image_urls: list[str] | None = None,
    ) -> Animal:
        if name is not None:
            animal.name = name
        if species is not None:
            animal.species = species
        if breed is not None:
            animal.breed = breed
        if age_years is not None:
            animal.age_years = age_years
        if gender is not None:
            animal.gender = gender
        if description is not None:
            animal.description = description
        if image_urls is not None:
            animal.images.clear()
            self.db.flush()
            for url in image_urls:
                animal.images.append(AnimalImage(animal_id=animal.id, url=url))

        self.db.commit()
        self.db.refresh(animal)
        return animal

    def archive_animal(self, animal: Animal, *, changed_by_user_id: int) -> Animal:
        previous_status = animal.status
        animal.status = AnimalStatus.ARCHIVED
        self.db.add(
            AnimalStatusHistory(
                animal_id=animal.id,
                previous_status=previous_status,
                new_status=AnimalStatus.ARCHIVED,
                changed_by=changed_by_user_id,
            )
        )
        self.db.commit()
        self.db.refresh(animal)
        return animal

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
