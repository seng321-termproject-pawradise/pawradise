from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, field_validator
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,   # full_name <-> fullName
        populate_by_name=True,      # Python tarafında full_name ile de oluşturulabilsin
        from_attributes=True,       # SQLAlchemy nesnesinden doğrudan okuyabilsin
    )

    @field_validator("*", mode="after")
    @classmethod
    def datetimes_as_utc(cls, value):
        """The database stores UTC times without a time zone (models/common.py: utcnow).
        Mark them as UTC so that the API returns e.g. "2026-12-13T12:00:00Z" and the
        browser converts them to local time correctly. Applies to every API schema."""
        if isinstance(value, datetime) and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value


class ErrorResponse(BaseModel):
    status: int
    error: str
    message: str
