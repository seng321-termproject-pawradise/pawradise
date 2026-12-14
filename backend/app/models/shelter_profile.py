from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.common import BigIntId, TimestampMixin, enum_column
from app.models.enums import ShelterStatus


class ShelterProfile(TimestampMixin, Base):
    __tablename__ = "shelter_profiles"

    id: Mapped[int] = mapped_column(BigIntId, primary_key=True, autoincrement=True)
    owner_user_id: Mapped[int] = mapped_column(
        BigIntId, ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_email: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    operating_hours: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[ShelterStatus] = mapped_column(
        enum_column(ShelterStatus), default=ShelterStatus.PENDING, nullable=False
    )