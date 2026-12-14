from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.common import BigIntId, TimestampMixin, enum_column
from app.models.enums import AnimalStatus


class Animal(TimestampMixin, Base):
    __tablename__ = "animals"
    __table_args__ = (Index("ix_animals_status_species_age", "status", "species", "age_years"),)

    id: Mapped[int] = mapped_column(BigIntId, primary_key=True, autoincrement=True)
    shelter_id: Mapped[int] = mapped_column(
        BigIntId, ForeignKey("shelter_profiles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    owner_adopter_id: Mapped[int | None] = mapped_column(
        BigIntId, ForeignKey("users.id", ondelete="RESTRICT"), index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    species: Mapped[str] = mapped_column(String(50), nullable=False)
    breed: Mapped[str] = mapped_column(String(100), nullable=False)
    age_years: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[AnimalStatus] = mapped_column(
        enum_column(AnimalStatus), default=AnimalStatus.AVAILABLE, nullable=False
    )

    images: Mapped[list["AnimalImage"]] = relationship(
        back_populates="animal", cascade="all, delete-orphan", order_by="AnimalImage.id"
    )
    @property
    def image_urls(self) -> list[str]:
        """The API exposes the images as a list of URLs (imageUrls)."""
        return [image.url for image in self.images]


class AnimalImage(Base):
    __tablename__ = "animal_images"

    id: Mapped[int] = mapped_column(BigIntId, primary_key=True, autoincrement=True)
    animal_id: Mapped[int] = mapped_column(
        BigIntId, ForeignKey("animals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)

    animal: Mapped[Animal] = relationship(back_populates="images")