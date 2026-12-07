import pytest

from app.core.deps import require_approved_shelter
from app.core.errors import Forbidden, error_body
from app.models import ShelterProfile, User
from app.models.enums import ShelterStatus, UserRole


def make_owner(db_session, shelter_status=None):
    owner = User(full_name="Owner", email="owner@example.com", password_hash="x", role=UserRole.SHELTER_OWNER)
    db_session.add(owner)
    db_session.flush()
    if shelter_status is not None:
        db_session.add(
            ShelterProfile(
                owner_user_id=owner.id,
                name="Happy Paws",
                address="Ankara",
                contact_email="shelter@example.com",
                phone="+90 312 000 00 00",
                status=shelter_status,
            )
        )
    db_session.commit()
    return owner


def test_approved_shelter_is_returned(db_session):
    owner = make_owner(db_session, ShelterStatus.APPROVED)
    shelter = require_approved_shelter(user=owner, db=db_session)
    assert shelter.owner_user_id == owner.id


@pytest.mark.parametrize("shelter_status", [ShelterStatus.PENDING, ShelterStatus.REJECTED, None])
def test_not_approved_or_missing_shelter_is_forbidden(db_session, shelter_status):
    owner = make_owner(db_session, shelter_status)
    with pytest.raises(Forbidden):
        require_approved_shelter(user=owner, db=db_session)


def test_422_uses_openapi_error_code():
    assert error_body(422, "x")["error"] == "UNPROCESSABLE_CONTENT"