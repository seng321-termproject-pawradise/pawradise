import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core import security
from app.core.database import get_db
from app.core.errors import Forbidden, Unauthorized
from app.models import ShelterProfile, User
from app.models.enums import ShelterStatus, UserRole
from app.repositories import shelter_repository, user_repository

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise Unauthorized()
    try:
        payload = security.decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise Unauthorized("The access token is invalid or expired.")

    user = user_repository.get_by_id(db, user_id)
    if user is None:
        raise Unauthorized("The access token is invalid or expired.")
    if user.banned:
        raise Forbidden("Your account is banned.")
    return user


def require_role(*roles: UserRole):
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise Forbidden()
        return user

    return checker


def load_approved_shelter(db: Session, user: User) -> ShelterProfile:
    """The shelter of the given owner; only Approved shelters may manage animals (K2)."""
    shelter = shelter_repository.get_by_owner(db, user.id)
    if shelter is None or shelter.status != ShelterStatus.APPROVED:
        raise Forbidden("Your shelter registration has not been approved yet.")
    return shelter


def require_approved_shelter(
    user: User = Depends(require_role(UserRole.SHELTER_OWNER)),
    db: Session = Depends(get_db),
) -> ShelterProfile:
    return load_approved_shelter(db, user)