from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import AnimalStatus, ShelterStatus, UserRole
from app.models.shelter_profile import ShelterProfile
from app.models.status_history import AnimalStatusHistory
from app.models.user import User


def _create_user(db: Session, *, email: str, role: UserRole) -> User:
    user = User(
        full_name="Test User",
        email=email,
        password_hash="hashed",
        role=role,
        banned=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _create_shelter(db: Session, *, owner_user_id: int, status: ShelterStatus) -> ShelterProfile:
    shelter = ShelterProfile(
        owner_user_id=owner_user_id,
        name="Happy Paws Shelter",
        address="123 Main St",
        contact_email="shelter@example.com",
        phone="555-0100",
        status=status,
    )
    db.add(shelter)
    db.commit()
    db.refresh(shelter)
    return shelter


def test_create_animal_success(client: TestClient, db_session: Session) -> None:
    owner = _create_user(db_session, email="owner@example.com", role=UserRole.SHELTER_OWNER)
    shelter = _create_shelter(db_session, owner_user_id=owner.id, status=ShelterStatus.APPROVED)

    response = client.post(
        "/api/animals",
        headers={"X-User-Id": str(owner.id)},
        json={
            "name": "Pamuk",
            "species": "Dog",
            "breed": "Golden Retriever",
            "ageYears": 2,
            "gender": "Female",
            "description": "Friendly and vaccinated.",
            "imageUrls": ["https://images.example.com/pamuk-1.jpg"],
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Pamuk"
    assert data["shelterId"] == shelter.id
    assert data["status"] == "Available"
    assert data["ownerAdopterId"] is None
    assert data["imageUrls"] == ["https://images.example.com/pamuk-1.jpg"]

    history = db_session.scalar(
        select(AnimalStatusHistory).where(AnimalStatusHistory.animal_id == data["id"])
    )
    assert history is not None
    assert history.previous_status is None
    assert history.new_status == AnimalStatus.AVAILABLE
    assert history.changed_by == owner.id


def test_create_animal_invalid_url_returns_400(client: TestClient, db_session: Session) -> None:
    owner = _create_user(db_session, email="owner2@example.com", role=UserRole.SHELTER_OWNER)
    _create_shelter(db_session, owner_user_id=owner.id, status=ShelterStatus.APPROVED)

    response = client.post(
        "/api/animals",
        headers={"X-User-Id": str(owner.id)},
        json={
            "name": "Pamuk",
            "species": "Dog",
            "ageYears": 2,
            "imageUrls": ["ftp://invalid.example.com/pamuk.jpg"],
        },
    )

    assert response.status_code == 400


def test_create_animal_unapproved_shelter_returns_403(
    client: TestClient, db_session: Session
) -> None:
    owner = _create_user(db_session, email="pending@example.com", role=UserRole.SHELTER_OWNER)
    _create_shelter(db_session, owner_user_id=owner.id, status=ShelterStatus.PENDING)

    response = client.post(
        "/api/animals",
        headers={"X-User-Id": str(owner.id)},
        json={
            "name": "Pamuk",
            "species": "Dog",
            "ageYears": 2,
            "imageUrls": ["https://images.example.com/pamuk.jpg"],
        },
    )

    assert response.status_code == 403


def test_create_animal_adopter_role_returns_403(client: TestClient, db_session: Session) -> None:
    adopter = _create_user(db_session, email="adopter@example.com", role=UserRole.ADOPTER)

    response = client.post(
        "/api/animals",
        headers={"X-User-Id": str(adopter.id)},
        json={
            "name": "Pamuk",
            "species": "Dog",
            "ageYears": 2,
            "imageUrls": ["https://images.example.com/pamuk.jpg"],
        },
    )

    assert response.status_code == 403
