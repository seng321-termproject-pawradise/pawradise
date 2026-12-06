from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import settings
from app.core.errors import Conflict, Forbidden, Unauthorized
from app.models import User
from app.models.enums import UserRole
from app.repositories import user_repository
from app.schemas.auth import LoginRequest, LoginResponse, RegisterRequest, UserOut


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _is_duplicate_email(error: IntegrityError) -> bool:
    """True if the error comes from the unique index on users.email.
    MySQL names the index (ix_users_email), SQLite names the column (users.email)."""
    message = str(error.orig)
    return "ix_users_email" in message or "users.email" in message


def register(db: Session, data: RegisterRequest) -> User:
    email = normalize_email(data.email)
    if user_repository.get_by_email(db, email):
        raise Conflict("This email address is already registered.")
    try:
        return user_repository.create(
            db,
            full_name=data.full_name.strip(),
            email=email,
            password_hash=security.hash_password(data.password),
            role=UserRole(data.role),
        )
    except IntegrityError as error:
        db.rollback()
        # Only a concurrent registration with the same email becomes 409;
        # any other constraint violation is a real error and is raised as it is.
        if _is_duplicate_email(error):
            raise Conflict("This email address is already registered.") from None
        raise


def login(db: Session, data: LoginRequest) -> LoginResponse:
    user = user_repository.get_by_email(db, normalize_email(data.email))
    if user is None or not security.verify_password(data.password, user.password_hash):
        raise Unauthorized("Invalid email or password.")
    if user.banned:
        raise Forbidden("Your account is banned.")
    token = security.create_access_token(user.id, user.role.value)
    return LoginResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )