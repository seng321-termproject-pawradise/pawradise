from fastapi import Depends

from app.core.deps import require_role
from app.models import User
from app.models.enums import UserRole

REGISTER = {"fullName": "Ayse Yilmaz", "email": "ayse@example.com", "password": "S3curePass!", "role": "ADOPTER"}


def register_and_login(client, **overrides):
    body = {**REGISTER, **overrides}
    client.post("/api/auth/register", json=body)
    response = client.post("/api/auth/login", json={"email": body["email"], "password": body["password"]})
    return response.json()["accessToken"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_returns_201_without_token(client):
    response = client.post("/api/auth/register", json=REGISTER)
    assert response.status_code == 201
    body = response.json()
    assert body["fullName"] == "Ayse Yilmaz"
    assert body["role"] == "ADOPTER"
    assert body["banned"] is False
    assert "password" not in body and "passwordHash" not in body and "accessToken" not in body


def test_register_shelter_owner(client):
    response = client.post("/api/auth/register", json={**REGISTER, "role": "SHELTER_OWNER"})
    assert response.status_code == 201
    assert response.json()["role"] == "SHELTER_OWNER"


def test_register_duplicate_email_returns_409(client):
    client.post("/api/auth/register", json=REGISTER)
    response = client.post("/api/auth/register", json=REGISTER)
    assert response.status_code == 409
    assert response.json()["error"] == "CONFLICT"


def test_register_admin_role_returns_400(client):
    response = client.post("/api/auth/register", json={**REGISTER, "role": "ADMIN"})
    assert response.status_code == 400
    assert response.json()["error"] == "BAD_REQUEST"


def test_register_short_password_returns_400(client):
    response = client.post("/api/auth/register", json={**REGISTER, "password": "short"})
    assert response.status_code == 400
    assert "password" in response.json()["message"]


def test_login_returns_token(client):
    client.post("/api/auth/register", json=REGISTER)
    response = client.post("/api/auth/login", json={"email": REGISTER["email"], "password": REGISTER["password"]})
    assert response.status_code == 200
    body = response.json()
    assert body["tokenType"] == "Bearer"
    assert body["expiresIn"] == 1800
    assert body["user"]["email"] == REGISTER["email"]


def test_login_wrong_password_returns_401(client):
    client.post("/api/auth/register", json=REGISTER)
    response = client.post("/api/auth/login", json={"email": REGISTER["email"], "password": "wrong-pass"})
    assert response.status_code == 401


def test_logout_with_token_returns_204(client):
    token = register_and_login(client)
    response = client.post("/api/auth/logout", headers=auth_header(token))
    assert response.status_code == 204


def test_logout_without_token_returns_401(client):
    response = client.post("/api/auth/logout")
    assert response.status_code == 401
    assert response.json()["error"] == "UNAUTHORIZED"


def test_invalid_token_returns_401(client):
    response = client.post("/api/auth/logout", headers=auth_header("not-a-real-token"))
    assert response.status_code == 401


def test_banned_user_token_returns_403(client, db_session):
    token = register_and_login(client)
    user = db_session.query(User).filter_by(email=REGISTER["email"]).one()
    user.banned = True
    db_session.commit()
    response = client.post("/api/auth/logout", headers=auth_header(token))
    assert response.status_code == 403


def test_require_role_blocks_wrong_role(client):
    @client.app.get("/api/_test/admin-only")
    def admin_only(user: User = Depends(require_role(UserRole.ADMIN))):
        return {"ok": True}

    token = register_and_login(client)
    response = client.get("/api/_test/admin-only", headers=auth_header(token))
    assert response.status_code == 403


def test_register_blank_full_name_returns_400(client):
    response = client.post("/api/auth/register", json={**REGISTER, "fullName": "   "})
    assert response.status_code == 400
    assert "fullName" in response.json()["message"]


def test_register_strips_full_name(client):
    response = client.post("/api/auth/register", json={**REGISTER, "fullName": "  Ayse Yilmaz  "})
    assert response.status_code == 201
    assert response.json()["fullName"] == "Ayse Yilmaz"