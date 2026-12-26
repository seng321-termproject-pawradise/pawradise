
import jwt
import pytest

from app.core import security


def test_hash_and_verify_password():
    hashed = security.hash_password("S3curePass!")
    assert hashed != "S3curePass!"
    assert security.verify_password("S3curePass!", hashed)
    assert not security.verify_password("wrong-pass", hashed)


def test_same_password_gives_different_hashes():
    # bcrypt adds a random salt, so hashing the same password twice gives two different hashes.
    first = security.hash_password("abc12345")
    second = security.hash_password("abc12345")
    assert first != second
    assert security.verify_password("abc12345", first)
    assert security.verify_password("abc12345", second)


def test_token_roundtrip():
    token = security.create_access_token(7, "ADOPTER")
    payload = security.decode_access_token(token)
    assert payload["sub"] == "7"
    assert payload["role"] == "ADOPTER"


def test_tampered_token_is_rejected():
    token = security.create_access_token(7, "ADOPTER")
    with pytest.raises(jwt.InvalidTokenError):
        security.decode_access_token(token + "x")


def test_expired_token_is_rejected(monkeypatch):
    monkeypatch.setattr(security.settings, "access_token_expire_minutes", -1)
    token = security.create_access_token(7, "ADOPTER")
    with pytest.raises(jwt.ExpiredSignatureError):
        security.decode_access_token(token)