from datetime import datetime
from typing import Literal

from app.models.enums import ApplicationStatus
from app.schemas.animal import AnimalOut
from app.schemas.common import CamelModel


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
