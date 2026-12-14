import bcrypt
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from app import seed
from app.models.enums import UserRole
from app.models.user import User


def count_users(db_session) -> int:
    return db_session.scalar(select(func.count()).select_from(User))


def test_creates_admin_with_hashed_password(db_session):
    result = seed.seed_admin(db_session, " Admin@Example.com ", "secret-pass")

    assert result == "created"
    admin = db_session.scalar(select(User))
    assert admin.email == "admin@example.com"
    assert admin.role == UserRole.ADMIN
    assert admin.banned is False
    assert admin.password_hash != "secret-pass"
    assert bcrypt.checkpw(b"secret-pass", admin.password_hash.encode("utf-8"))


def test_running_twice_does_not_create_a_second_admin(db_session):
    seed.seed_admin(db_session, "admin@example.com", "secret-pass")

    result = seed.seed_admin(db_session, "admin@example.com", "secret-pass")

    assert result == "exists"
    assert count_users(db_session) == 1


@pytest.mark.parametrize(("email", "password"), [("", "secret-pass"), ("admin@example.com", "")])
def test_skips_when_email_or_password_is_missing(db_session, email, password):
    assert seed.seed_admin(db_session, email, password) == "skipped"
    assert count_users(db_session) == 0


@pytest.mark.parametrize("password", ["short", "x" * 73])
def test_rejects_password_outside_bcrypt_limits(db_session, password):
    with pytest.raises(ValueError):
        seed.seed_admin(db_session, "admin@example.com", password)
    assert count_users(db_session) == 0


def test_main_reads_settings_and_reports_result(db_session, monkeypatch, capsys):
    monkeypatch.setattr(seed, "SessionLocal", sessionmaker(bind=db_session.get_bind()))
    monkeypatch.setattr(seed.settings, "admin_email", "admin@example.com")
    monkeypatch.setattr(seed.settings, "admin_password", "secret-pass")

    assert seed.main() == "created"
    assert seed.main() == "exists"
    assert "admin account created" in capsys.readouterr().out
    assert count_users(db_session) == 1
