from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.animal import Animal, AnimalImage
from app.models.enums import AnimalStatus, ShelterStatus, UserRole
from app.models.shelter_profile import ShelterProfile
from app.models.status_history import AnimalStatusHistory
from app.models.user import User


def _seed_shelter_and_animal(
    db: Session,
    *,
    email: str = "owner@example.com",
    animal_status: AnimalStatus = AnimalStatus.AVAILABLE,
) -> tuple[User, ShelterProfile, Animal]:
    owner = User(
        full_name="Shelter Owner",
        email=email,
        password_hash="hashed",
        role=UserRole.SHELTER_OWNER,
        banned=False,
    )
    db.add(owner)
    db.flush()

    shelter = ShelterProfile(
        owner_user_id=owner.id,
        name="Happy Paws",
        address="123 Main St",
        contact_email="shelter@example.com",
        phone="555-0100",
        status=ShelterStatus.APPROVED,
    )
    db.add(shelter)
    db.flush()

    animal = Animal(
        shelter_id=shelter.id,
        name="Pamuk",
        species="Dog",
        breed="Golden Retriever",
        age_years=2,
        gender="Female",
        description="Friendly.",
        status=animal_status,
    )
    db.add(animal)
    db.flush()
    db.add(AnimalImage(animal_id=animal.id, url="https://images.example.com/pamuk.jpg"))
    db.commit()
    db.refresh(animal)
    return owner, shelter, animal


def test_update_animal_patch_success_no_history(client: TestClient, db_session: Session) -> None:
    owner, _, animal = _seed_shelter_and_animal(db_session)

    response = client.patch(
        f"/api/animals/{animal.id}",
        headers={"X-User-Id": str(owner.id)},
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
    _, _, animal = _seed_shelter_and_animal(db_session, email="owner1@example.com")
    other_owner, _, _ = _seed_shelter_and_animal(db_session, email="owner2@example.com")

    response = client.patch(
        f"/api/animals/{animal.id}",
        headers={"X-User-Id": str(other_owner.id)},
        json={"name": "Hacked"},
    )

    assert response.status_code == 403


def test_archive_animal_by_owner_success(client: TestClient, db_session: Session) -> None:
    owner, _, animal = _seed_shelter_and_animal(db_session)

    response = client.post(
        f"/api/animals/{animal.id}/archive",
        headers={"X-User-Id": str(owner.id)},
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
    _, _, animal = _seed_shelter_and_animal(db_session)
    admin = User(
        full_name="Admin User",
        email="admin@example.com",
        password_hash="hashed",
        role=UserRole.ADMIN,
        banned=False,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)

    response = client.post(
        f"/api/animals/{animal.id}/archive",
        headers={"X-User-Id": str(admin.id)},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Archived"


def test_archive_reserved_animal_returns_409(client: TestClient, db_session: Session) -> None:
    owner, _, animal = _seed_shelter_and_animal(
        db_session, animal_status=AnimalStatus.RESERVED
    )

    response = client.post(
        f"/api/animals/{animal.id}/archive",
        headers={"X-User-Id": str(owner.id)},
    )

    assert response.status_code == 409
