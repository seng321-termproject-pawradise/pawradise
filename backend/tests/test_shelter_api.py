"""US-02 (POST /api/shelters) and US-06 (GET and PATCH /api/shelters/me)."""

import pytest

from app.models import ShelterProfile
from app.models.enums import ShelterStatus, UserRole
from tests.factories import auth_header, make_shelter, make_user

URL = "/api/shelters"
ME = "/api/shelters/me"

VALID = {
    "name": "Pati Dostlari Shelter",
    "address": "Ankara, Türkiye",
    "contactEmail": "contact@patidostlari.example",
    "phone": "+90 312 555 0101",
    "description": "A local animal shelter.",
    "operatingHours": "Mon-Fri 09:00-17:00",
}


def assert_error(response, status):
    assert response.status_code == status
    body = response.json()
    assert body["status"] == status
    assert body["message"]


@pytest.fixture
def owner(db_session):
    user = make_user(db_session, role=UserRole.SHELTER_OWNER)
    db_session.commit()
    return user


# ---------- US-02: POST /api/shelters ----------


def test_owner_creates_profile_as_pending(client, db_session, owner):
    response = client.post(URL, json=VALID, headers=auth_header(owner))

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "Pending"
    assert body["ownerUserId"] == owner.id
    assert body["contactEmail"] == VALID["contactEmail"]
    assert body["operatingHours"] == VALID["operatingHours"]
    assert "createdAt" in body and "updatedAt" in body
    assert db_session.query(ShelterProfile).filter_by(owner_user_id=owner.id).count() == 1


def test_optional_fields_can_be_left_out(client, owner):
    data = {k: VALID[k] for k in ("name", "address", "contactEmail", "phone")}

    response = client.post(URL, json=data, headers=auth_header(owner))

    assert response.status_code == 201
    assert response.json()["description"] is None


def test_status_in_request_is_rejected(client, owner):
    # K2: a new request always starts as Pending; the client cannot choose the status.
    response = client.post(URL, json={**VALID, "status": "Approved"}, headers=auth_header(owner))

    assert_error(response, 400)


@pytest.mark.parametrize(
    "change",
    [
        {"name": ""},
        {"name": "   "},
        {"contactEmail": "not-an-email"},
        {"phone": "1" * 31},
        {"address": None},
    ],
)
def test_invalid_fields_return_400(client, owner, change):
    response = client.post(URL, json={**VALID, **change}, headers=auth_header(owner))

    assert_error(response, 400)


def test_missing_required_field_returns_400(client, owner):
    data = {k: v for k, v in VALID.items() if k != "phone"}

    assert_error(client.post(URL, json=data, headers=auth_header(owner)), 400)


@pytest.mark.parametrize("status", list(ShelterStatus))
def test_second_request_returns_409(client, db_session, owner, status):
    # One profile per owner; a Rejected shelter cannot apply again (K3).
    make_shelter(db_session, owner=owner, status=status)
    db_session.commit()

    response = client.post(URL, json=VALID, headers=auth_header(owner))

    assert_error(response, 409)
    assert db_session.query(ShelterProfile).filter_by(owner_user_id=owner.id).count() == 1


def test_create_without_token_returns_401(client):
    assert_error(client.post(URL, json=VALID), 401)


@pytest.mark.parametrize("role", [UserRole.ADOPTER, UserRole.ADMIN])
def test_create_with_other_role_returns_403(client, db_session, role):
    user = make_user(db_session, role=role)
    db_session.commit()

    assert_error(client.post(URL, json=VALID, headers=auth_header(user)), 403)


def test_banned_owner_returns_403(client, db_session):
    user = make_user(db_session, role=UserRole.SHELTER_OWNER, banned=True)
    db_session.commit()

    assert_error(client.post(URL, json=VALID, headers=auth_header(user)), 403)


# ---------- US-06: GET /api/shelters/me ----------


@pytest.mark.parametrize("status", list(ShelterStatus))
def test_owner_sees_own_profile_with_status(client, db_session, owner, status):
    shelter = make_shelter(db_session, owner=owner, status=status)
    make_shelter(db_session)  # another owner's shelter must not be returned
    db_session.commit()

    response = client.get(ME, headers=auth_header(owner))

    assert response.status_code == 200
    assert response.json()["id"] == shelter.id
    assert response.json()["status"] == status.value


def test_get_without_profile_returns_404(client, owner):
    assert_error(client.get(ME, headers=auth_header(owner)), 404)


def test_get_without_token_returns_401(client):
    assert_error(client.get(ME), 401)


@pytest.mark.parametrize("role", [UserRole.ADOPTER, UserRole.ADMIN])
def test_get_with_other_role_returns_403(client, db_session, role):
    user = make_user(db_session, role=role)
    db_session.commit()

    assert_error(client.get(ME, headers=auth_header(user)), 403)


def test_get_as_banned_owner_returns_403(client, db_session):
    user = make_user(db_session, role=UserRole.SHELTER_OWNER, banned=True)
    make_shelter(db_session, owner=user)
    db_session.commit()

    assert_error(client.get(ME, headers=auth_header(user)), 403)


# ---------- US-06: PATCH /api/shelters/me ----------


def test_owner_updates_only_sent_fields(client, db_session, owner):
    shelter = make_shelter(db_session, owner=owner, status=ShelterStatus.APPROVED)
    db_session.commit()
    old_name = shelter.name

    response = client.patch(
        ME,
        json={"address": "İzmir", "operatingHours": "Every day 10:00-18:00"},
        headers=auth_header(owner),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["address"] == "İzmir"
    assert body["operatingHours"] == "Every day 10:00-18:00"
    assert body["name"] == old_name
    assert body["status"] == "Approved"


def test_empty_update_changes_nothing(client, db_session, owner):
    shelter = make_shelter(db_session, owner=owner)
    db_session.commit()

    response = client.patch(ME, json={}, headers=auth_header(owner))

    assert response.status_code == 200
    assert response.json()["name"] == shelter.name


def test_status_cannot_be_changed_through_patch(client, db_session, owner):
    make_shelter(db_session, owner=owner, status=ShelterStatus.PENDING)
    db_session.commit()

    response = client.patch(ME, json={"status": "Approved"}, headers=auth_header(owner))

    assert_error(response, 400)
    assert client.get(ME, headers=auth_header(owner)).json()["status"] == "Pending"


@pytest.mark.parametrize(
    "change", [{"name": None}, {"name": ""}, {"contactEmail": "wrong"}, {"phone": None}]
)
def test_invalid_update_returns_400(client, db_session, owner, change):
    make_shelter(db_session, owner=owner)
    db_session.commit()

    assert_error(client.patch(ME, json=change, headers=auth_header(owner)), 400)


@pytest.mark.parametrize(
    "field, column", [("description", "description"), ("operatingHours", "operating_hours")]
)
def test_optional_field_can_be_cleared(client, db_session, owner, field, column):
    # description and operatingHours are nullable in the OpenAPI contract.
    shelter = make_shelter(db_session, owner=owner)
    setattr(shelter, column, "Old text")
    db_session.commit()

    response = client.patch(ME, json={field: None}, headers=auth_header(owner))

    assert response.status_code == 200
    assert response.json()[field] is None


def test_update_does_not_change_another_owners_profile(client, db_session, owner):
    make_shelter(db_session, owner=owner)
    other = make_shelter(db_session)
    other_name = other.name
    db_session.commit()

    response = client.patch(ME, json={"name": "New name"}, headers=auth_header(owner))

    assert response.status_code == 200
    db_session.refresh(other)
    assert other.name == other_name


def test_update_without_profile_returns_404(client, owner):
    assert_error(client.patch(ME, json={"name": "New"}, headers=auth_header(owner)), 404)


def test_update_without_token_returns_401(client):
    assert_error(client.patch(ME, json={"name": "New"}), 401)


@pytest.mark.parametrize("role", [UserRole.ADOPTER, UserRole.ADMIN])
def test_update_with_other_role_returns_403(client, db_session, role):
    user = make_user(db_session, role=role)
    db_session.commit()

    assert_error(client.patch(ME, json={"name": "New"}, headers=auth_header(user)), 403)


def test_update_as_banned_owner_returns_403(client, db_session):
    user = make_user(db_session, role=UserRole.SHELTER_OWNER, banned=True)
    shelter = make_shelter(db_session, owner=user)
    old_name = shelter.name
    db_session.commit()

    assert_error(client.patch(ME, json={"name": "New"}, headers=auth_header(user)), 403)
    db_session.refresh(shelter)
    assert shelter.name == old_name
