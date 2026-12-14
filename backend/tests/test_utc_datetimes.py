"""Every API datetime is returned as UTC with an explicit offset ("Z")."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.enums import UserRole
from tests.factories import auth_header, make_animal, make_application, make_shelter, make_user


def test_animal_timestamps_are_utc(client: TestClient, db_session: Session) -> None:
    animal = make_animal(db_session, make_shelter(db_session))
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    data = client.get(f"/api/animals/{animal.id}", headers=auth_header(adopter)).json()

    assert data["createdAt"].endswith("Z")
    assert data["updatedAt"].endswith("Z")


def test_application_timestamps_are_utc(client: TestClient, db_session: Session) -> None:
    adopter = make_user(db_session, role=UserRole.ADOPTER)
    make_application(db_session, make_animal(db_session, make_shelter(db_session)), adopter=adopter)

    data = client.get("/api/applications", headers=auth_header(adopter)).json()

    assert data[0]["createdAt"].endswith("Z")
    assert data[0]["updatedAt"].endswith("Z")
