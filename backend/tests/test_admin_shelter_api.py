import pytest

from app.core.security import create_access_token
from app.models.enums import ShelterStatus, UserRole
from app.models.shelter_profile import ShelterProfile
from app.models.user import User

BASE = "/api/admin/shelters"
ENDPOINTS = [
    ("GET", f"{BASE}/requests"),
    ("POST", f"{BASE}/1/approve"),
    ("POST", f"{BASE}/1/reject"),
]


@pytest.fixture
def make_headers(db_session):
    def create(role=UserRole.ADMIN, banned=False):
        user = User(
            full_name="Test User",
            email=f"{role.value}-{banned}@example.com",
            password_hash="test-only",
            role=role,
            banned=banned,
        )
        db_session.add(user)
        db_session.commit()
        token = create_access_token(user.id, role.value)
        return {"Authorization": f"Bearer {token}"}

    return create


@pytest.fixture
def shelter(db_session):
    owner = User(
        full_name="Shelter Owner",
        email="shelter-owner@example.com",
        password_hash="test-only",
        role=UserRole.SHELTER_OWNER,
    )
    db_session.add(owner)
    db_session.flush()

    record = ShelterProfile(
        owner_user_id=owner.id,
        name="Happy Paws",
        address="Ankara",
        contact_email="contact@example.com",
        phone="+90 312 555 00 00",
        status=ShelterStatus.PENDING,
    )
    db_session.add(record)
    db_session.commit()
    return record


def assert_error(response, status, code):
    assert response.status_code == status
    body = response.json()
    assert body["status"] == status
    assert body["error"] == code
    assert isinstance(body["message"], str)
    assert body["message"]


def test_admin_lists_pending_requests(client, make_headers, shelter):
    response = client.get(f"{BASE}/requests", headers=make_headers())

    assert response.status_code == 200
    assert len(response.json()) == 1
    item = response.json()[0]
    assert item["id"] == shelter.id
    assert item["ownerUserId"] == shelter.owner_user_id
    assert item["status"] == "Pending"
    assert item["contactEmail"] == shelter.contact_email
    assert "createdAt" in item
    assert "updatedAt" in item
    assert "owner_user_id" not in item


def test_admin_gets_empty_list(client, make_headers):
    response = client.get(f"{BASE}/requests", headers=make_headers())

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("status", list(ShelterStatus))
def test_admin_filters_by_status(
    client, db_session, make_headers, shelter, status
):
    shelter.status = status
    db_session.commit()

    response = client.get(
        f"{BASE}/requests",
        params={"status": status.value},
        headers=make_headers(),
    )

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [shelter.id]


@pytest.mark.parametrize(
    ("action", "expected"),
    [("approve", ShelterStatus.APPROVED), ("reject", ShelterStatus.REJECTED)],
)
def test_admin_decides_request(
    client, db_session, make_headers, shelter, action, expected
):
    response = client.post(
        f"{BASE}/{shelter.id}/{action}",
        headers=make_headers(),
    )

    assert response.status_code == 200
    assert response.json()["id"] == shelter.id
    assert response.json()["status"] == expected.value
    db_session.refresh(shelter)
    assert shelter.status == expected


@pytest.mark.parametrize(
    "initial", [ShelterStatus.APPROVED, ShelterStatus.REJECTED]
)
@pytest.mark.parametrize("action", ["approve", "reject"])
def test_completed_decision_returns_conflict(
    client, db_session, make_headers, shelter, initial, action
):
    shelter.status = initial
    db_session.commit()

    response = client.post(
        f"{BASE}/{shelter.id}/{action}",
        headers=make_headers(),
    )

    assert_error(response, 409, "CONFLICT")
    db_session.refresh(shelter)
    assert shelter.status == initial


@pytest.mark.parametrize("action", ["approve", "reject"])
def test_unknown_shelter_returns_404(client, make_headers, action):
    response = client.post(
        f"{BASE}/999999/{action}",
        headers=make_headers(),
    )

    assert_error(response, 404, "NOT_FOUND")


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
@pytest.mark.parametrize(
    "headers",
    [{}, {"Authorization": "Bearer invalid-token"}],
)
def test_authentication_is_required(client, method, path, headers):
    response = client.request(method, path, headers=headers)

    assert_error(response, 401, "UNAUTHORIZED")


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
@pytest.mark.parametrize("role", [UserRole.ADOPTER, UserRole.SHELTER_OWNER])
def test_non_admin_is_forbidden(
    client, db_session, make_headers, shelter, method, path, role
):
    response = client.request(method, path, headers=make_headers(role))

    assert_error(response, 403, "FORBIDDEN")
    db_session.refresh(shelter)
    assert shelter.status == ShelterStatus.PENDING


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
def test_banned_admin_is_forbidden(
    client, db_session, make_headers, shelter, method, path
):
    response = client.request(
        method, path, headers=make_headers(banned=True)
    )

    assert_error(response, 403, "FORBIDDEN")
    db_session.refresh(shelter)
    assert shelter.status == ShelterStatus.PENDING


def test_invalid_status_returns_400(client, make_headers):
    response = client.get(
        f"{BASE}/requests",
        params={"status": "Unknown"},
        headers=make_headers(),
    )

    assert_error(response, 400, "BAD_REQUEST")