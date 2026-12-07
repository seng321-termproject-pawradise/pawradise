from datetime import datetime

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