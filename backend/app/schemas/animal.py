from datetime import datetime
from urllib.parse import urlparse

from fastapi import HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import AnimalStatus


def _validate_http_url(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "status": 400,
                "error": "Bad Request",
                "message": f"Invalid image URL '{url}'. Only HTTP and HTTPS URLs are allowed.",
            },
        )
    return url.strip()


class NewAnimal(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(..., min_length=1, max_length=100)
    species: str = Field(..., min_length=1, max_length=50)
    breed: str = Field(default="Mixed", max_length=100)
    age_years: int = Field(..., alias="ageYears", ge=0)
    gender: str = Field(default="Unknown", max_length=20)
    description: str | None = None
    image_urls: list[str] = Field(..., alias="imageUrls", min_length=1)

    @field_validator("image_urls")
    @classmethod
    def validate_image_urls(cls, urls: list[str]) -> list[str]:
        if not urls:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "status": 400,
                    "error": "Bad Request",
                    "message": "At least one image URL is required.",
                },
            )
        return [_validate_http_url(u) for u in urls]


class AnimalUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str | None = Field(default=None, min_length=1, max_length=100)
    species: str | None = Field(default=None, min_length=1, max_length=50)
    breed: str | None = Field(default=None, max_length=100)
    age_years: int | None = Field(default=None, alias="ageYears", ge=0)
    gender: str | None = Field(default=None, max_length=20)
    description: str | None = None
    image_urls: list[str] | None = Field(default=None, alias="imageUrls")

    @field_validator("image_urls")
    @classmethod
    def validate_optional_image_urls(cls, urls: list[str] | None) -> list[str] | None:
        if urls is None:
            return None
        if not urls:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "status": 400,
                    "error": "Bad Request",
                    "message": "At least one image URL is required when imageUrls is provided.",
                },
            )
        return [_validate_http_url(u) for u in urls]


class AnimalResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

    id: int
    shelter_id: int = Field(serialization_alias="shelterId")
    owner_adopter_id: int | None = Field(default=None, serialization_alias="ownerAdopterId")
    name: str
    species: str
    breed: str
    age_years: int = Field(serialization_alias="ageYears")
    gender: str
    description: str | None = None
    image_urls: list[str] = Field(serialization_alias="imageUrls")
    status: AnimalStatus
    created_at: datetime = Field(serialization_alias="createdAt")
    updated_at: datetime = Field(serialization_alias="updatedAt")
