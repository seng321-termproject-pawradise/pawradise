from datetime import datetime

from app.models.enums import AnimalStatus
from app.schemas.common import CamelModel


class AnimalOut(CamelModel):
    id: int
    shelter_id: int
    name: str
    species: str
    breed: str
    age_years: int
    gender: str
    description: str | None = None
    image_urls: list[str]
    status: AnimalStatus
    owner_adopter_id: int | None = None
    created_at: datetime
    updated_at: datetime