from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import AnimalStatus, ShelterStatus, UserRole
from app.models.status_history import AnimalStatusHistory
from tests.factories import auth_header, make_shelter, make_user


def test_create_animal_success(client: TestClient, db_session: Session) -> None:
    owner = make_user(db_session, email="owner@example.com", role=UserRole.SHELTER_OWNER)
    shelter = make_shelter(db_session, owner=owner, status=ShelterStatus.APPROVED)

    response = client.post(
        "/api/animals",
        headers=auth_header(owner),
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
    owner = make_user(db_session, email="owner2@example.com", role=UserRole.SHELTER_OWNER)
    make_shelter(db_session, owner=owner, status=ShelterStatus.APPROVED)

    response = client.post(
        "/api/animals",
        headers=auth_header(owner),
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
    owner = make_user(db_session, email="pending@example.com", role=UserRole.SHELTER_OWNER)
    make_shelter(db_session, owner=owner, status=ShelterStatus.PENDING)

    response = client.post(
        "/api/animals",
        headers=auth_header(owner),
        json={
            "name": "Pamuk",
            "species": "Dog",
            "ageYears": 2,
            "imageUrls": ["https://images.example.com/pamuk.jpg"],
        },
    )

    assert response.status_code == 403


def test_create_animal_adopter_role_returns_403(client: TestClient, db_session: Session) -> None:
    adopter = make_user(db_session, email="adopter@example.com", role=UserRole.ADOPTER)

    response = client.post(
        "/api/animals",
        headers=auth_header(adopter),
        json={
            "name": "Pamuk",
            "species": "Dog",
            "ageYears": 2,
            "imageUrls": ["https://images.example.com/pamuk.jpg"],
        },
    )

    assert response.status_code == 403
