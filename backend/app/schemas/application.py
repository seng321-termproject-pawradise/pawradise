from datetime import datetime
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, field_validator

from app.models.enums import ApplicationStatus
from app.schemas.animal import AnimalOut
from app.schemas.common import CamelModel


class ApplicationDocumentIn(CamelModel):
    """A-06: documents are submitted as links, not as uploaded files."""

    type: str = Field(..., min_length=1, max_length=50)
    url: str = Field(..., min_length=1, max_length=2048)

    @field_validator("type")
    @classmethod
    def normalize_type(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        parsed = urlparse(value.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Document links must be HTTP or HTTPS URLs.")
        return value.strip()


class NewApplication(CamelModel):
    """Request body of POST /applications (submitApplication)."""

    animal_id: int = Field(..., ge=1)
    lives_in_apartment: bool
    documents: list[ApplicationDocumentIn]
    note: str | None = Field(default=None, max_length=2000)


class ApplicationDocumentOut(CamelModel):
    type: str
    url: str


class ApplicationOut(CamelModel):
    id: int
    animal_id: int
    adopter_id: int
    lives_in_apartment: bool
    documents: list[ApplicationDocumentOut]
    note: str | None = None
    status: ApplicationStatus
    created_at: datetime
    updated_at: datetime


class ApprovalResult(CamelModel):
    application: ApplicationOut
    animal: AnimalOut
    auto_rejected_application_ids: list[int]


class StatusChangeOut(CamelModel):
    """StatusChange (BR-09, NFR-09): one recorded status change of an application."""

    id: int
    entity_type: Literal["APPLICATION"] = "APPLICATION"
    entity_id: int
    previous_status: ApplicationStatus | None
    new_status: ApplicationStatus
    changed_by: int
    changed_at: datetime


class ApplicationDetailOut(ApplicationOut):
    """ApplicationDetail: the application with its full status history (getApplication)."""

    status_history: list[StatusChangeOut]
