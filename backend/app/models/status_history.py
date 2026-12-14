from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, event
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.common import BigIntId, enum_column, utcnow
from app.models.enums import AnimalStatus, ApplicationStatus


class AnimalStatusHistory(Base):
    __tablename__ = "animal_status_history"

    id: Mapped[int] = mapped_column(BigIntId, primary_key=True, autoincrement=True)
    animal_id: Mapped[int] = mapped_column(
        BigIntId, ForeignKey("animals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    previous_status: Mapped[AnimalStatus | None] = mapped_column(enum_column(AnimalStatus))
    new_status: Mapped[AnimalStatus] = mapped_column(enum_column(AnimalStatus), nullable=False)
    changed_by: Mapped[int] = mapped_column(
        BigIntId, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class ApplicationStatusHistory(Base):
    __tablename__ = "application_status_history"

    id: Mapped[int] = mapped_column(BigIntId, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        BigIntId, ForeignKey("applications.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    previous_status: Mapped[ApplicationStatus | None] = mapped_column(enum_column(ApplicationStatus))
    new_status: Mapped[ApplicationStatus] = mapped_column(enum_column(ApplicationStatus), nullable=False)
    changed_by: Mapped[int] = mapped_column(
        BigIntId, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class StatusHistoryIsImmutable(Exception):
    """Raised when code tries to change or delete a status history record (A-08)."""


def _reject_change(mapper, connection, target):
    raise StatusHistoryIsImmutable(
        f"{type(target).__name__} records cannot be changed or deleted (A-08)."
    )


for _model in (AnimalStatusHistory, ApplicationStatusHistory):
    event.listen(_model, "before_update", _reject_change)
    event.listen(_model, "before_delete", _reject_change)
