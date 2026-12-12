"""US-11 (FR-15): GET /api/animals/{animalId}."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.enums import AnimalStatus, ShelterStatus, UserRole
from tests.factories import auth_header, make_animal, make_shelter, make_user


def test_adopter_gets_animal_details(client: TestClient, db_session: Session) -> None:
    shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=shelter, species="Dog")
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.get(f"/api/animals/{animal.id}", headers=auth_header(adopter))

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == animal.id
    assert data["shelterId"] == shelter.id
    assert data["name"] == animal.name
    assert data["species"] == "Dog"
    assert data["ageYears"] == 2
    assert data["status"] == "Available"
    assert data["imageUrls"] == ["https://images.example.com/animal.jpg"]


# K22: the detail endpoint is not filtered by status, because Screens 7, 11 and 13
# also show Reserved, Adopted and Archived animals.
@pytest.mark.parametrize(
    "animal_status",
    [AnimalStatus.RESERVED, AnimalStatus.ADOPTED, AnimalStatus.ARCHIVED],
)
def test_animal_in_any_status_is_returned(
    client: TestClient, db_session: Session, animal_status: AnimalStatus
) -> None:
    shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=shelter, status=animal_status)
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.get(f"/api/animals/{animal.id}", headers=auth_header(adopter))

    assert response.status_code == 200
    assert response.json()["status"] == animal_status.value


@pytest.mark.parametrize("role", [UserRole.SHELTER_OWNER, UserRole.ADMIN])
def test_other_roles_can_view_animal(
    client: TestClient, db_session: Session, role: UserRole
) -> None:
    shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=shelter)
    user = make_user(db_session, role=role)

    response = client.get(f"/api/animals/{animal.id}", headers=auth_header(user))

    assert response.status_code == 200


def test_unknown_animal_returns_404(client: TestClient, db_session: Session) -> None:
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.get("/api/animals/999999", headers=auth_header(adopter))

    assert response.status_code == 404
    assert response.json()["error"] == "NOT_FOUND"


def test_missing_token_returns_401(client: TestClient, db_session: Session) -> None:
    shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=shelter)

    response = client.get(f"/api/animals/{animal.id}")

    assert response.status_code == 401
