from app.schemas.auth import UserOut
from app.schemas.common import CamelModel


class BanUserResponse(CamelModel):
    user: UserOut
    auto_rejected_application_ids: list[int]