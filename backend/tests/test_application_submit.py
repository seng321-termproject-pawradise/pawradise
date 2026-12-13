"""US-12 (FR-16): POST /api/applications (submitApplication)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Application, ApplicationStatusHistory
from app.models.enums import AnimalStatus, ApplicationStatus, UserRole
from tests.factories import auth_header, make_animal, make_application, make_shelter, make_user

PERMISSION = {"type": "APARTMENT_PERMISSION", "url": "https://docs.example.com/permission.pdf"}


def body(animal_id: int, lives_in_apartment: bool = False, documents=None, note=None) -> dict:
    data = {
        "animalId": animal_id,
        "livesInApartment": lives_in_apartment,
        "documents": documents if documents is not None else [],
    }
    if note is not None:
        data["note"] = note
    return data


# --- Scenario 1: success ----------------------------------------------------------------


def test_adopter_submits_application(client: TestClient, db_session: Session) -> None:
    animal = make_animal(db_session, make_shelter(db_session), species="Cat")
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.post(
        "/api/applications",
        json=body(animal.id, documents=[PERMISSION], note="I have a garden."),
        headers=auth_header(adopter),
    )

    assert response.status_code == 201
    data = response.json()
    assert data["animalId"] == animal.id
    assert data["adopterId"] == adopter.id
    assert data["status"] == "Pending"
    assert data["livesInApartment"] is False
    assert data["documents"] == [PERMISSION]
    assert data["note"] == "I have a garden."
    assert "createdAt" in data and "updatedAt" in data


def test_submission_is_recorded_in_status_history(client: TestClient, db_session: Session) -> None:
    animal = make_animal(db_session, make_shelter(db_session))
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.post("/api/applications", json=body(animal.id), headers=auth_header(adopter))

    application_id = response.json()["id"]
    history = db_session.scalars(
        select(ApplicationStatusHistory).where(
            ApplicationStatusHistory.application_id == application_id
        )
    ).all()
    assert len(history) == 1
    assert history[0].previous_status is None
    assert history[0].new_status == ApplicationStatus.PENDING
    assert history[0].changed_by == adopter.id


def test_animal_stays_available_after_submission(client: TestClient, db_session: Session) -> None:
    animal = make_animal(db_session, make_shelter(db_session))
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    client.post("/api/applications", json=body(animal.id), headers=auth_header(adopter))

    db_session.refresh(animal)
    assert animal.status == AnimalStatus.AVAILABLE


# --- Scenario 2: BR-06 apartment dog rule ------------------------------------------------


def test_apartment_dog_without_permission_returns_422(
    client: TestClient, db_session: Session
) -> None:
    animal = make_animal(db_session, make_shelter(db_session), species="Dog")
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.post(
        "/api/applications",
        json=body(animal.id, lives_in_apartment=True),
        headers=auth_header(adopter),
    )

    assert response.status_code == 422
    assert response.json()["error"] == "UNPROCESSABLE_CONTENT"
    assert db_session.scalars(select(Application)).all() == []


def test_apartment_dog_with_permission_is_accepted(client: TestClient, db_session: Session) -> None:
    animal = make_animal(db_session, make_shelter(db_session), species="Dog")
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.post(
        "/api/applications",
        json=body(animal.id, lives_in_apartment=True, documents=[PERMISSION]),
        headers=auth_header(adopter),
    )

    assert response.status_code == 201


@pytest.mark.parametrize("species, lives_in_apartment", [("Cat", True), ("Dog", False)])
def test_permission_not_needed_otherwise(
    client: TestClient, db_session: Session, species: str, lives_in_apartment: bool
) -> None:
    animal = make_animal(db_session, make_shelter(db_session), species=species)
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.post(
        "/api/applications",
        json=body(animal.id, lives_in_apartment=lives_in_apartment),
        headers=auth_header(adopter),
    )

    assert response.status_code == 201


# --- Scenario 3: banned user, other roles ------------------------------------------------


def test_banned_adopter_gets_403(client: TestClient, db_session: Session) -> None:
    animal = make_animal(db_session, make_shelter(db_session))
    adopter = make_user(db_session, role=UserRole.ADOPTER, banned=True)

    response = client.post("/api/applications", json=body(animal.id), headers=auth_header(adopter))

    assert response.status_code == 403
    assert db_session.scalars(select(Application)).all() == []


@pytest.mark.parametrize("role", [UserRole.SHELTER_OWNER, UserRole.ADMIN])
def test_non_adopter_gets_403(client: TestClient, db_session: Session, role: UserRole) -> None:
    animal = make_animal(db_session, make_shelter(db_session))
    user = make_user(db_session, role=role)

    response = client.post("/api/applications", json=body(animal.id), headers=auth_header(user))

    assert response.status_code == 403


def test_missing_token_returns_401(client: TestClient, db_session: Session) -> None:
    animal = make_animal(db_session, make_shelter(db_session))

    response = client.post("/api/applications", json=body(animal.id))

    assert response.status_code == 401


# --- Scenario 4: several adopters may apply for the same animal ---------------------------


def test_second_adopter_can_apply_for_same_animal(client: TestClient, db_session: Session) -> None:
    animal = make_animal(db_session, make_shelter(db_session))
    make_application(db_session, animal, adopter=make_user(db_session))
    second = make_user(db_session, role=UserRole.ADOPTER)

    response = client.post("/api/applications", json=body(animal.id), headers=auth_header(second))

    assert response.status_code == 201
    assert response.json()["status"] == "Pending"


# --- K23: one Pending application per adopter and animal --------------------------------


def test_second_pending_application_of_same_adopter_returns_409(
    client: TestClient, db_session: Session
) -> None:
    animal = make_animal(db_session, make_shelter(db_session))
    adopter = make_user(db_session, role=UserRole.ADOPTER)
    make_application(db_session, animal, adopter=adopter)

    response = client.post("/api/applications", json=body(animal.id), headers=auth_header(adopter))

    assert response.status_code == 409
    assert response.json()["message"] == "You already have a pending application for this animal."


@pytest.mark.parametrize("old_status", [ApplicationStatus.WITHDRAWN, ApplicationStatus.REJECTED])
def test_adopter_can_apply_again_after_withdrawn_or_rejected(
    client: TestClient, db_session: Session, old_status: ApplicationStatus
) -> None:
    animal = make_animal(db_session, make_shelter(db_session))
    adopter = make_user(db_session, role=UserRole.ADOPTER)
    make_application(db_session, animal, adopter=adopter, status=old_status)

    response = client.post("/api/applications", json=body(animal.id), headers=auth_header(adopter))

    assert response.status_code == 201


def test_pending_application_for_another_animal_does_not_block(
    client: TestClient, db_session: Session
) -> None:
    shelter = make_shelter(db_session)
    adopter = make_user(db_session, role=UserRole.ADOPTER)
    make_application(db_session, make_animal(db_session, shelter), adopter=adopter)
    other_animal = make_animal(db_session, shelter)

    response = client.post(
        "/api/applications", json=body(other_animal.id), headers=auth_header(adopter)
    )

    assert response.status_code == 201


# --- Scenario 5 and 6: animal not available, unknown animal ------------------------------


@pytest.mark.parametrize(
    "animal_status", [AnimalStatus.RESERVED, AnimalStatus.ADOPTED, AnimalStatus.ARCHIVED]
)
def test_animal_not_available_returns_409(
    client: TestClient, db_session: Session, animal_status: AnimalStatus
) -> None:
    animal = make_animal(db_session, make_shelter(db_session), status=animal_status)
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.post("/api/applications", json=body(animal.id), headers=auth_header(adopter))

    assert response.status_code == 409
    assert response.json()["error"] == "CONFLICT"


def test_unknown_animal_returns_404(client: TestClient, db_session: Session) -> None:
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.post("/api/applications", json=body(999999), headers=auth_header(adopter))

    assert response.status_code == 404


# --- Request validation (400) ------------------------------------------------------------


@pytest.mark.parametrize(
    "bad_body",
    [
        {"livesInApartment": False, "documents": []},  # animalId missing
        {"animalId": 1, "documents": []},  # livesInApartment missing
        {"animalId": 1, "livesInApartment": False},  # documents missing
        {"animalId": 1, "livesInApartment": False, "documents": [{"type": "X", "url": "ftp://x.org/a"}]},
        {"animalId": 1, "livesInApartment": False, "documents": [{"type": "X", "url": "not a url"}]},
    ],
)
def test_invalid_body_returns_400(client: TestClient, db_session: Session, bad_body: dict) -> None:
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.post("/api/applications", json=bad_body, headers=auth_header(adopter))

    assert response.status_code == 400
