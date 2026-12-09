from datetime import datetime
from urllib.parse import urlparse

from pydantic import Field, field_validator

from app.models.enums import AnimalStatus
from app.schemas.common import CamelModel


def validate_http_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Invalid image URL '{url}'. Only HTTP and HTTPS URLs are allowed.")
    return url.strip()


class NewAnimal(CamelModel):
    name: str = Field(..., min_length=1, max_length=100)
    species: str = Field(..., min_length=1, max_length=50)
    breed: str = Field(default="Mixed", max_length=100)
    age_years: int = Field(..., ge=0)
    gender: str = Field(default="Unknown", max_length=20)
    description: str | None = None
    image_urls: list[str] = Field(..., min_length=1)

    @field_validator("image_urls")
    @classmethod
    def validate_image_urls(cls, urls: list[str]) -> list[str]:
        if not urls:
            raise ValueError("At least one image URL is required.")
        return [validate_http_url(u) for u in urls]


class AnimalUpdate(CamelModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    species: str | None = Field(default=None, min_length=1, max_length=50)
    breed: str | None = Field(default=None, max_length=100)
    age_years: int | None = Field(default=None, ge=0)
    gender: str | None = Field(default=None, max_length=20)
    description: str | None = None
    image_urls: list[str] | None = None

    @field_validator("image_urls")
    @classmethod
    def validate_optional_image_urls(cls, urls: list[str] | None) -> list[str] | None:
        if urls is None:
            return None
        if not urls:
            raise ValueError("At least one image URL is required when imageUrls is provided.")
        return [validate_http_url(u) for u in urls]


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
