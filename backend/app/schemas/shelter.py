from typing import Annotated

from pydantic import ConfigDict, EmailStr, StringConstraints, model_validator

from app.schemas.common import CamelModel

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Address = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
Hours = Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)]

# Fields that are NOT NULL in shelter_profiles; PATCH may change them but not clear them.
REQUIRED_FIELDS = ("name", "address", "contact_email", "phone")


class ShelterCreate(CamelModel):
    """NewShelterProfile (US-02, FR-03). The status is not part of the request."""

    model_config = ConfigDict(extra="forbid")

    name: Name
    address: Address
    contact_email: EmailStr
    phone: Phone
    description: str | None = None
    operating_hours: Hours | None = None


class ShelterUpdate(CamelModel):
    """ShelterProfileUpdate (US-06, FR-07). All fields optional; the status cannot be changed."""

    # extra="forbid": a body with "status" (or any unknown field) is rejected with 400.
    model_config = ConfigDict(extra="forbid")

    name: Name | None = None
    address: Address | None = None
    contact_email: EmailStr | None = None
    phone: Phone | None = None
    description: str | None = None
    operating_hours: Hours | None = None

    @model_validator(mode="after")
    def required_fields_not_null(self):
        for field in REQUIRED_FIELDS:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be empty")
        return self
