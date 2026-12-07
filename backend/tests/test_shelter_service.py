"""Service-level tests for US-02: the duplicate-owner constraint path (IntegrityError → 409).

These tests simulate a concurrent second request with monkeypatch; they do not run two
real transactions against MySQL."""

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.errors import Conflict
from app.models import ShelterProfile
from app.models.enums import UserRole
from app.schemas.shelter import ShelterCreate
from app.services import shelter_service
from tests.factories import make_user


def make_request(**overrides):
    data = {
        "name": "Pati Dostlari Shelter",
        "address": "Ankara",
        "contact_email": "contact@patidostlari.example",
        "phone": "+90 312 555 0101",
    }
    data.update(overrides)
    return ShelterCreate(**data)


@pytest.fixture
def owner(db_session):
    user = make_user(db_session, role=UserRole.SHELTER_OWNER)
    db_session.commit()
    return user


def test_concurrent_second_request_raises_conflict(db_session, owner, monkeypatch):
    # The second request passed the "no profile yet" check before the first one was saved,
    # so only the unique owner_user_id constraint stops it.
    shelter_service.create_profile(db_session, owner, make_request())
    monkeypatch.setattr(shelter_service.repository, "get_by_owner", lambda db, owner_user_id: None)

    with pytest.raises(Conflict):
        shelter_service.create_profile(db_session, owner, make_request(name="Second"))

    assert db_session.query(ShelterProfile).filter_by(owner_user_id=owner.id).count() == 1


def test_session_is_usable_after_conflict(db_session, owner, monkeypatch):
    shelter_service.create_profile(db_session, owner, make_request())
    with monkeypatch.context() as patch:
        patch.setattr(shelter_service.repository, "get_by_owner", lambda db, owner_user_id: None)
        with pytest.raises(Conflict):
            shelter_service.create_profile(db_session, owner, make_request())

    # After the rollback the same session must still work for another owner.
    other = make_user(db_session, role=UserRole.SHELTER_OWNER)
    db_session.commit()
    assert shelter_service.create_profile(db_session, other, make_request()).id is not None


def test_other_integrity_error_is_not_turned_into_conflict(db_session, owner, monkeypatch):
    def failing_create(db, owner_user_id, fields):
        raise IntegrityError("INSERT ...", {}, Exception("some other constraint"))

    monkeypatch.setattr(shelter_service.repository, "create", failing_create)

    with pytest.raises(IntegrityError):
        shelter_service.create_profile(db_session, owner, make_request())


@pytest.mark.parametrize(
    "message",
    [
        "UNIQUE constraint failed: shelter_profiles.owner_user_id",
        "(1062, \"Duplicate entry '7' for key 'shelter_profiles.owner_user_id'\")",
        "(1062, \"Duplicate entry '7' for key 'owner_user_id'\")",
    ],
)
def test_duplicate_owner_message_is_recognized(message):
    error = IntegrityError("INSERT INTO shelter_profiles ...", {}, Exception(message))
    assert shelter_service._is_duplicate_owner(error)


def test_other_message_is_not_recognized():
    error = IntegrityError("INSERT ...", {}, Exception("FOREIGN KEY constraint failed"))
    assert not shelter_service._is_duplicate_owner(error)
