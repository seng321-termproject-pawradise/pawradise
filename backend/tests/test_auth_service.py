import pytest
from sqlalchemy.exc import IntegrityError

from app.core.errors import Conflict, Forbidden, Unauthorized
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services import auth_service
from app.models import User

def make_register(**overrides):
    data = {"full_name": "Ayse Yilmaz", "email": "Ayse@Example.com", "password": "S3curePass!", "role": "ADOPTER"}
    data.update(overrides)
    return RegisterRequest(**data)


def test_register_hashes_password_and_normalizes_email(db_session):
    user = auth_service.register(db_session, make_register())
    assert user.id is not None
    assert user.email == "ayse@example.com"
    assert user.password_hash != "S3curePass!"
    assert user.banned is False


def test_register_duplicate_email_raises_conflict(db_session):
    auth_service.register(db_session, make_register())
    with pytest.raises(Conflict):
        auth_service.register(db_session, make_register(email="ayse@example.com"))


def test_login_success_returns_token(db_session):
    auth_service.register(db_session, make_register())
    result = auth_service.login(db_session, LoginRequest(email="ayse@example.com", password="S3curePass!"))
    assert result.access_token
    assert result.expires_in == 1800
    assert result.user.email == "ayse@example.com"


def test_login_wrong_password_raises_unauthorized(db_session):
    auth_service.register(db_session, make_register())
    with pytest.raises(Unauthorized):
        auth_service.login(db_session, LoginRequest(email="ayse@example.com", password="wrong-pass"))


def test_login_unknown_email_raises_unauthorized(db_session):
    with pytest.raises(Unauthorized):
        auth_service.login(db_session, LoginRequest(email="nobody@example.com", password="whatever1"))


def test_login_banned_user_raises_forbidden(db_session):
    user = auth_service.register(db_session, make_register())
    user.banned = True
    db_session.commit()
    with pytest.raises(Forbidden):
        auth_service.login(db_session, LoginRequest(email="ayse@example.com", password="S3curePass!"))


def test_register_race_on_same_email_raises_conflict(db_session, monkeypatch):
    # İkinci istek, birincisi kaydedilmeden önce kontrolü geçmiş gibi davranıyoruz
    auth_service.register(db_session, make_register())
    monkeypatch.setattr(auth_service.user_repository, "get_by_email", lambda db, email: None)
    with pytest.raises(Conflict):
        auth_service.register(db_session, make_register())


def test_register_other_integrity_error_is_not_turned_into_conflict(db_session, monkeypatch):
    # A constraint violation that is not about the email must not look like "email already registered"
    def failing_create(db, **kwargs):
        raise IntegrityError("INSERT INTO users ...", {}, Exception("some other constraint"))

    monkeypatch.setattr(auth_service.user_repository, "create", failing_create)
    with pytest.raises(IntegrityError):
        auth_service.register(db_session, make_register())


def test_mysql_duplicate_email_message_is_recognized():
    error = IntegrityError(
        "INSERT INTO users ...",
        {},
        Exception("(1062, \"Duplicate entry 'ayse@example.com' for key 'users.ix_users_email'\")"),
    )
    assert auth_service._is_duplicate_email(error)

    def test_session_is_usable_after_duplicate_email_conflict(db_session, monkeypatch):
    auth_service.register(db_session, make_register())
    with monkeypatch.context() as patch:
        patch.setattr(auth_service.user_repository, "get_by_email", lambda db, email: None)
        with pytest.raises(Conflict):
            auth_service.register(db_session, make_register())

    # After the rollback the same session must still work
    other = auth_service.register(db_session, make_register(email="other@example.com"))
    assert other.id is not None
    assert db_session.query(User).count() == 2