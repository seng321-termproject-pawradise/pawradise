from datetime import UTC, datetime
from typing import Literal

from pydantic import field_validator

from app.models import AnimalStatusHistory, ApplicationStatusHistory
from app.schemas.common import CamelModel


class StatusChange(CamelModel):
    """One recorded status change (OpenAPI schema ``StatusChange``, BR-09).

    Used for both history tables: GET /animals/{animalId}/status-history and
    ``ApplicationDetail.statusHistory``.
    """

    id: int
    entity_type: Literal["ANIMAL", "APPLICATION"]
    entity_id: int
    previous_status: str | None
    new_status: str
    changed_by: int
    changed_at: datetime

    @field_validator("changed_at")
    @classmethod
    def as_utc(cls, value: datetime) -> datetime:
        # The database stores UTC without a time zone; mark it as UTC for the API.
        return value if value.tzinfo else value.replace(tzinfo=UTC)

    @classmethod
    def from_animal(cls, entry: AnimalStatusHistory) -> "StatusChange":
        return cls(
            id=entry.id,
            entity_type="ANIMAL",
            entity_id=entry.animal_id,
            previous_status=entry.previous_status.value if entry.previous_status else None,
            new_status=entry.new_status.value,
            changed_by=entry.changed_by,
            changed_at=entry.changed_at,
        )

    @classmethod
    def from_application(cls, entry: ApplicationStatusHistory) -> "StatusChange":
        return cls(
            id=entry.id,
            entity_type="APPLICATION",
            entity_id=entry.application_id,
            previous_status=entry.previous_status.value if entry.previous_status else None,
            new_status=entry.new_status.value,
            changed_by=entry.changed_by,
            changed_at=entry.changed_at,
        )
