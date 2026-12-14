import pytest

from app.core.security import create_access_token
from app.models.enums import UserRole
from app.models.user import User

BASE = "/api/admin/users"


@pytest.fixture
def accounts(db_session):
    users = {}
    for name, role in [
        ("admin", UserRole.ADMIN),
        ("other_admin", UserRole.ADMIN),
        ("adopter", UserRole.ADOPTER),
        ("owner", UserRole.SHELTER_OWNER),
        ("target", UserRole.ADOPTER),
    ]:
        user = User(
            full_name=f"Test {name}",
            email=f"{name}@example.com",
            password_hash="test-only",
            role=role,
        )
        db_session.add(user)
        users[name] = user

    db_session.commit()
    return users


def headers(user):
    token = create_access_token(user.id, user.role.value)
    return {"Authorization": f"Bearer {token}"}


def assert_error(response, status, code):
    assert response.status_code == status
    body = response.json()
    assert body["status"] == status
    assert body["error"] == code
    assert isinstance(body["message"], str)
    assert body["message"]


def test_admin_bans_user(client, db_session, accounts):
    target = accounts["target"]

    response = client.post(
        f"{BASE}/{target.id}/ban",
        headers=headers(accounts["admin"]),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["user"]["id"] == target.id
    assert body["user"]["banned"] is True
    assert body["user"]["fullName"] == target.full_name
    assert body["autoRejectedApplicationIds"] == []
    assert "password" not in body["user"]
    assert "passwordHash" not in body["user"]
    db_session.refresh(target)
    assert target.banned is True


def test_admin_unbans_user(client, db_session, accounts):
    target = accounts["target"]
    target.banned = True
    db_session.commit()

    response = client.post(
        f"{BASE}/{target.id}/unban",
        headers=headers(accounts["admin"]),
    )

    assert response.status_code == 200
    assert response.json()["id"] == target.id
    assert response.json()["banned"] is False
    db_session.refresh(target)
    assert target.banned is False


@pytest.mark.parametrize("action", ["ban", "unban"])
def test_unchanged_ban_state_returns_409(
    client, db_session, accounts, action
):
    target = accounts["target"]
    target.banned = action == "ban"
    db_session.commit()
    original = target.banned

    response = client.post(
        f"{BASE}/{target.id}/{action}",
        headers=headers(accounts["admin"]),
    )

    assert_error(response, 409, "CONFLICT")
    db_session.refresh(target)
    assert target.banned == original


@pytest.mark.parametrize("target_name", ["admin", "other_admin"])
def test_admin_accounts_cannot_be_banned(
    client, db_session, accounts, target_name
):
    target = accounts[target_name]

    response = client.post(
        f"{BASE}/{target.id}/ban",
        headers=headers(accounts["admin"]),
    )

    assert_error(response, 403, "FORBIDDEN")
    assert response.json()["message"] == "Admin accounts cannot be banned."
    db_session.refresh(target)
    assert target.banned is False


@pytest.mark.parametrize("action", ["ban", "unban"])
def test_unknown_user_returns_404(client, accounts, action):
    response = client.post(
        f"{BASE}/999999/{action}",
        headers=headers(accounts["admin"]),
    )

    assert_error(response, 404, "NOT_FOUND")


@pytest.mark.parametrize("action", ["ban", "unban"])
@pytest.mark.parametrize(
    "auth_headers",
    [{}, {"Authorization": "Bearer invalid-token"}],
)
def test_authentication_required(
    client, db_session, accounts, action, auth_headers
):
    target = accounts["target"]
    target.banned = action == "unban"
    db_session.commit()
    original = target.banned

    response = client.post(
        f"{BASE}/{target.id}/{action}",
        headers=auth_headers,
    )

    assert_error(response, 401, "UNAUTHORIZED")
    db_session.refresh(target)
    assert target.banned == original


@pytest.mark.parametrize("action", ["ban", "unban"])
@pytest.mark.parametrize("actor", ["adopter", "owner"])
def test_non_admin_cannot_change_ban_state(
    client, db_session, accounts, action, actor
):
    target = accounts["target"]
    target.banned = action == "unban"
    db_session.commit()
    original = target.banned

    response = client.post(
        f"{BASE}/{target.id}/{action}",
        headers=headers(accounts[actor]),
    )

    assert_error(response, 403, "FORBIDDEN")
    db_session.refresh(target)
    assert target.banned == original


@pytest.mark.parametrize("action", ["ban", "unban"])
def test_banned_admin_cannot_change_ban_state(
    client, db_session, accounts, action
):
    admin = accounts["admin"]
    auth_headers = headers(admin)
    admin.banned = True

    target = accounts["target"]
    target.banned = action == "unban"
    db_session.commit()
    original = target.banned

    response = client.post(
        f"{BASE}/{target.id}/{action}",
        headers=auth_headers,
    )

    assert_error(response, 403, "FORBIDDEN")
    db_session.refresh(target)
    assert target.banned == original


def test_existing_token_is_blocked_after_ban(client, accounts):
    target = accounts["target"]
    target_headers = headers(target)

    before = client.post("/api/auth/logout", headers=target_headers)
    assert before.status_code == 204

    response = client.post(
        f"{BASE}/{target.id}/ban",
        headers=headers(accounts["admin"]),
    )
    assert response.status_code == 200

    after = client.post("/api/auth/logout", headers=target_headers)
    assert_error(after, 403, "FORBIDDEN")
def test_admin_lists_users_without_secrets(client, db_session, accounts):
    accounts["target"].banned = True
    db_session.commit()

    response = client.get(BASE, headers=headers(accounts["admin"]))

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body] == sorted(
        user.id for user in accounts.values()
    )

    by_id = {item["id"]: item for item in body}
    for user in accounts.values():
        assert by_id[user.id] == {
            "id": user.id,
            "fullName": user.full_name,
            "email": user.email,
            "role": user.role.value,
            "banned": user.banned,
        }


@pytest.mark.parametrize("role", list(UserRole))
def test_admin_filters_users_by_role(client, accounts, role):
    response = client.get(
        BASE,
        params={"role": role.value},
        headers=headers(accounts["admin"]),
    )

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == sorted(
        user.id for user in accounts.values() if user.role == role
    )


def test_admin_list_returns_empty_for_unmatched_role(
    client, db_session, accounts
):
    accounts["owner"].role = UserRole.ADOPTER
    db_session.commit()

    response = client.get(
        BASE,
        params={"role": UserRole.SHELTER_OWNER.value},
        headers=headers(accounts["admin"]),
    )

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    "auth_headers",
    [{}, {"Authorization": "Bearer invalid-token"}],
)
def test_list_users_requires_authentication(client, accounts, auth_headers):
    response = client.get(BASE, headers=auth_headers)
    assert_error(response, 401, "UNAUTHORIZED")


@pytest.mark.parametrize("actor", ["adopter", "owner"])
def test_list_users_rejects_non_admin(client, accounts, actor):
    response = client.get(BASE, headers=headers(accounts[actor]))
    assert_error(response, 403, "FORBIDDEN")


def test_list_users_rejects_banned_admin(client, db_session, accounts):
    admin = accounts["admin"]
    auth_headers = headers(admin)
    admin.banned = True
    db_session.commit()

    response = client.get(BASE, headers=auth_headers)
    assert_error(response, 403, "FORBIDDEN")


def test_list_users_rejects_invalid_role(client, accounts):
    response = client.get(
        BASE,
        params={"role": "INVALID"},
        headers=headers(accounts["admin"]),
    )
    assert_error(response, 400, "BAD_REQUEST")