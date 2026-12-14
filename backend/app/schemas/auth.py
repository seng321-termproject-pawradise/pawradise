from typing import Annotated, Literal

from pydantic import EmailStr, Field, StringConstraints

from app.models.enums import UserRole
from app.schemas.common import CamelModel


class RegisterRequest(CamelModel):
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: Literal["SHELTER_OWNER", "ADOPTER"]


class LoginRequest(CamelModel):
    email: EmailStr
    password: str


class UserOut(CamelModel):
    id: int
    full_name: str
    email: EmailStr
    role: UserRole
    banned: bool


class LoginResponse(CamelModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: UserOut