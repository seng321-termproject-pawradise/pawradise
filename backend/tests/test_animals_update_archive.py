from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import AnimalStatus, ShelterStatus, UserRole
from app.models.status_history import AnimalStatusHistory
from tests.factories import auth_header, make_animal, make_shelter, make_user


def test_update_animal_patch_success_no_history(client: TestClient, db_session: Session) -> None:
    owner = make_user(db_session, email="owner1@example.com", role=UserRole.SHELTER_OWNER)
    shelter = make_shelter(db_session, owner=owner, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=shelter, status=AnimalStatus.AVAILABLE)

    response = client.patch(
        f"/api/animals/{animal.id}",
        headers=auth_header(owner),
        json={"description": "Friendly and vaccinated.", "ageYears": 3},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["description"] == "Friendly and vaccinated."
    assert data["ageYears"] == 3

    history = db_session.scalars(
        select(AnimalStatusHistory).where(AnimalStatusHistory.animal_id == animal.id)
    ).all()
    assert len(history) == 0


def test_update_animal_other_shelter_returns_403(client: TestClient, db_session: Session) -> None:
    owner1 = make_user(db_session, email="owner1b@example.com", role=UserRole.SHELTER_OWNER)
    shelter1 = make_shelter(db_session, owner=owner1, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=shelter1, status=AnimalStatus.AVAILABLE)

    owner2 = make_user(db_session, email="owner2b@example.com", role=UserRole.SHELTER_OWNER)
    make_shelter(db_session, owner=owner2, status=ShelterStatus.APPROVED)

    response = client.patch(
        f"/api/animals/{animal.id}",
        headers=auth_header(owner2),
        json={"name": "Hacked"},
    )

    assert response.status_code == 403


def test_archive_animal_by_owner_success(client: TestClient, db_session: Session) -> None:
    owner = make_user(db_session, email="owner3@example.com", role=UserRole.SHELTER_OWNER)
    shelter = make_shelter(db_session, owner=owner, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=shelter, status=AnimalStatus.AVAILABLE)

    response = client.post(
        f"/api/animals/{animal.id}/archive",
        headers=auth_header(owner),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Archived"

    history = db_session.scalar(
        select(AnimalStatusHistory).where(AnimalStatusHistory.animal_id == animal.id)
    )
    assert history is not None
    assert history.previous_status == AnimalStatus.AVAILABLE
    assert history.new_status == AnimalStatus.ARCHIVED
    assert history.changed_by == owner.id


def test_archive_animal_by_admin_success(client: TestClient, db_session: Session) -> None:
    owner = make_user(db_session, email="owner4@example.com", role=UserRole.SHELTER_OWNER)
    shelter = make_shelter(db_session, owner=owner, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=shelter, status=AnimalStatus.AVAILABLE)
    admin = make_user(db_session, email="admin@example.com", role=UserRole.ADMIN)

    response = client.post(
        f"/api/animals/{animal.id}/archive",
        headers=auth_header(admin),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Archived"


def test_archive_reserved_animal_returns_409(client: TestClient, db_session: Session) -> None:
    owner = make_user(db_session, email="owner5@example.com", role=UserRole.SHELTER_OWNER)
    shelter = make_shelter(db_session, owner=owner, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=shelter, status=AnimalStatus.RESERVED)

    response = client.post(
        f"/api/animals/{animal.id}/archive",
        headers=auth_header(owner),
    )

    assert response.status_code == 409
