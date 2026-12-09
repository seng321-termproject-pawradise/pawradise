import pytest

from app.core import security
from app.models import (
    Animal,
    AnimalStatusHistory,
    Application,
    ShelterProfile,
    User,
)
from app.models.enums import AnimalStatus, ApplicationStatus, UserRole
from app.models.status_history import StatusHistoryIsImmutable
from app.repositories import history_repository
from app.schemas.status_history import StatusChange

# --- test data -------------------------------------------------------------


def make_user(db, email, role):
    user = User(full_name=email.split("@")[0], email=email, password_hash="x", role=role)
    db.add(user)
    db.flush()
    return user


def make_shelter(db, owner):
    shelter = ShelterProfile(
        owner_user_id=owner.id,
        name=f"Shelter of {owner.full_name}",
        address="Ankara",
        contact_email=owner.email,
        phone="+90 312 555 01 23",
    )
    db.add(shelter)
    db.flush()
    return shelter


def new_animal(db, shelter):
    animal = Animal(
        shelter_id=shelter.id, name="Pamuk", species="Dog", breed="Golden Retriever",
        age_years=2, gender="Female",
    )
    db.add(animal)
    db.flush()
    return animal


def change_animal_status(db, animal, new_status, changed_by, *, first=False):
    """The same pattern the services use: record the change, then set the status."""
    previous = None if first else animal.status
    history_repository.record_animal_change(db, animal.id, previous, new_status, changed_by)
    animal.status = new_status


@pytest.fixture
def data(db_session):
    """Two shelter owners, an admin, an adopter and one animal with three status changes."""
    owner = make_user(db_session, "owner@example.com", UserRole.SHELTER_OWNER)
    other_owner = make_user(db_session, "other@example.com", UserRole.SHELTER_OWNER)
    admin = make_user(db_session, "admin@example.com", UserRole.ADMIN)
    adopter = make_user(db_session, "adopter@example.com", UserRole.ADOPTER)
    shelter = make_shelter(db_session, owner)
    make_shelter(db_session, other_owner)

    animal = new_animal(db_session, shelter)
    change_animal_status(db_session, animal, AnimalStatus.AVAILABLE, owner.id, first=True)
    change_animal_status(db_session, animal, AnimalStatus.RESERVED, owner.id)
    change_animal_status(db_session, animal, AnimalStatus.ADOPTED, owner.id)
    db_session.commit()
    return {"owner": owner, "other_owner": other_owner, "admin": admin, "adopter": adopter,
            "shelter": shelter, "animal": animal}


def auth_header(user):
    return {"Authorization": f"Bearer {security.create_access_token(user.id, user.role.value)}"}


# --- reading and immutability ----------------------------------------------


def test_animal_history_is_listed_oldest_first(db_session, data):
    entries = history_repository.list_for_animal(db_session, data["animal"].id)

    assert [(e.previous_status, e.new_status) for e in entries] == [
        (None, AnimalStatus.AVAILABLE),
        (AnimalStatus.AVAILABLE, AnimalStatus.RESERVED),
        (AnimalStatus.RESERVED, AnimalStatus.ADOPTED),
    ]
    assert all(e.changed_by == data["owner"].id for e in entries)


def test_application_history_is_listed_oldest_first(db_session, data):
    application = Application(
        adopter_id=data["adopter"].id, animal_id=data["animal"].id, lives_in_apartment=False
    )
    db_session.add(application)
    db_session.flush()
    adopter_id, owner_id = data["adopter"].id, data["owner"].id
    history_repository.record_application_change(
        db_session, application.id, None, ApplicationStatus.PENDING, adopter_id
    )
    history_repository.record_application_change(
        db_session, application.id, ApplicationStatus.PENDING, ApplicationStatus.APPROVED, owner_id
    )
    db_session.commit()

    entries = history_repository.list_for_application(db_session, application.id)
    assert [(e.previous_status, e.new_status, e.changed_by) for e in entries] == [
        (None, ApplicationStatus.PENDING, adopter_id),
        (ApplicationStatus.PENDING, ApplicationStatus.APPROVED, owner_id),
    ]


def test_rollback_removes_status_change_and_history_together(db_session, data):
    animal = data["animal"]
    before = len(history_repository.list_for_animal(db_session, animal.id))

    change_animal_status(db_session, animal, AnimalStatus.ARCHIVED, data["owner"].id)
    db_session.flush()
    db_session.rollback()

    db_session.refresh(animal)
    assert animal.status == AnimalStatus.ADOPTED
    assert len(history_repository.list_for_animal(db_session, animal.id)) == before


@pytest.mark.parametrize("action", ["update", "delete"])
def test_history_records_cannot_be_changed_or_deleted(db_session, data, action):
    entry = history_repository.list_for_animal(db_session, data["animal"].id)[0]

    if action == "update":
        entry.new_status = AnimalStatus.ARCHIVED
    else:
        db_session.delete(entry)

    with pytest.raises(StatusHistoryIsImmutable):
        db_session.flush()
    db_session.rollback()


def test_status_change_schema_for_application_history(db_session, data):
    application = Application(
        adopter_id=data["adopter"].id, animal_id=data["animal"].id, lives_in_apartment=True
    )
    db_session.add(application)
    db_session.flush()
    history_repository.record_application_change(
        db_session, application.id, None, ApplicationStatus.PENDING, data["adopter"].id
    )
    db_session.commit()
    entry = history_repository.list_for_application(db_session, application.id)[0]

    body = StatusChange.from_application(entry).model_dump(by_alias=True, mode="json")

    assert body["entityType"] == "APPLICATION"
    assert body["entityId"] == application.id
    assert body["previousStatus"] is None
    assert body["newStatus"] == "Pending"
    assert body["changedAt"].endswith("Z")


# --- GET /api/animals/{animalId}/status-history ------------------------------


def url(animal_id):
    return f"/api/animals/{animal_id}/status-history"


def test_shelter_owner_gets_history_oldest_first(client, data):
    response = client.get(url(data["animal"].id), headers=auth_header(data["owner"]))

    assert response.status_code == 200
    body = response.json()
    assert [(c["previousStatus"], c["newStatus"]) for c in body] == [
        (None, "Available"),
        ("Available", "Reserved"),
        ("Reserved", "Adopted"),
    ]
    first = body[0]
    assert set(first) == {
        "id", "entityType", "entityId", "previousStatus", "newStatus", "changedBy", "changedAt"
    }
    assert first["entityType"] == "ANIMAL"
    assert first["entityId"] == data["animal"].id
    assert first["changedBy"] == data["owner"].id


def test_admin_gets_history_of_any_animal(client, data):
    response = client.get(url(data["animal"].id), headers=auth_header(data["admin"]))

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_animal_without_history_returns_empty_list(client, db_session, data):
    animal = new_animal(db_session, data["shelter"])
    db_session.commit()

    response = client.get(url(animal.id), headers=auth_header(data["owner"]))

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("user_key", ["other_owner", "adopter"])
def test_other_shelter_owner_and_adopter_get_403(client, data, user_key):
    response = client.get(url(data["animal"].id), headers=auth_header(data[user_key]))

    assert response.status_code == 403
    assert response.json()["error"] == "FORBIDDEN"


def test_without_token_returns_401(client, data):
    assert client.get(url(data["animal"].id)).status_code == 401


def test_unknown_animal_returns_404(client, data):
    response = client.get(url(9999), headers=auth_header(data["owner"]))

    assert response.status_code == 404
    assert response.json()["error"] == "NOT_FOUND"


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
def test_history_cannot_be_changed_through_the_api(client, db_session, data, method):
    response = getattr(client, method)(url(data["animal"].id), headers=auth_header(data["admin"]))

    assert response.status_code == 405
    count = db_session.query(AnimalStatusHistory).count()
    assert count == 3
