from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.schemas.animal import AnimalResponse, AnimalUpdate, NewAnimal
from app.services.animal_service import AnimalService

router = APIRouter(prefix="/api/animals", tags=["Animals"])


def get_current_user(
    x_user_id: int | None = Header(default=None, alias="X-User-Id"),
    db: Session = Depends(get_db),
) -> User:
    """Temporary auth dependency until US-01 (#79) is merged into develop."""
    if x_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"status": 401, "error": "Unauthorized", "message": "Authentication required."},
        )
    user = db.get(User, x_user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"status": 401, "error": "Unauthorized", "message": "Invalid user credentials."},
        )
    return user


@router.post("", response_model=AnimalResponse, status_code=status.HTTP_201_CREATED)
def create_animal(
    payload: NewAnimal,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnimalResponse:
    service = AnimalService(db)
    return service.create_animal(current_user=current_user, payload=payload)


@router.patch("/{animal_id}", response_model=AnimalResponse)
def update_animal(
    animal_id: int,
    payload: AnimalUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnimalResponse:
    service = AnimalService(db)
    return service.update_animal(current_user=current_user, animal_id=animal_id, payload=payload)


@router.post("/{animal_id}/archive", response_model=AnimalResponse)
def archive_animal(
    animal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnimalResponse:
    service = AnimalService(db)
    return service.archive_animal(current_user=current_user, animal_id=animal_id)
