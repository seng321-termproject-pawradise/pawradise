from datetime import datetime

from app.models.enums import ShelterStatus
from app.schemas.common import CamelModel


class ShelterResponse(CamelModel):
    id: int
    owner_user_id: int
    name: str
    address: str
    contact_email: str
    phone: str
    description: str | None = None
    operating_hours: str | None = None
    status: ShelterStatus
    created_at: datetime
    updated_at: datetime