"""US-10 (FR-13, FR-14): GET /api/animals with the role rules of K22."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.enums import AnimalStatus, ShelterStatus, UserRole
from tests.factories import auth_header, make_animal, make_shelter, make_user


def ids(response) -> set[int]:
    return {animal["id"] for animal in response.json()}


# --- Adopter: only Available animals -------------------------------------------------


def test_adopter_sees_only_available_animals(client: TestClient, db_session: Session) -> None:
    shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    available = make_animal(db_session, shelter=shelter, status=AnimalStatus.AVAILABLE)
    for other in (AnimalStatus.RESERVED, AnimalStatus.ADOPTED, AnimalStatus.ARCHIVED):
        make_animal(db_session, shelter=shelter, status=other)
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.get("/api/animals", headers=auth_header(adopter))

    assert response.status_code == 200
    assert ids(response) == {available.id}
    assert response.json()[0]["imageUrls"] == ["https://images.example.com/animal.jpg"]


def test_adopter_may_ask_for_available_explicitly(client: TestClient, db_session: Session) -> None:
    shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    available = make_animal(db_session, shelter=shelter)
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.get("/api/animals?status=Available", headers=auth_header(adopter))

    assert response.status_code == 200
    assert ids(response) == {available.id}


def test_adopter_asking_for_other_status_gets_403(client: TestClient, db_session: Session) -> None:
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.get("/api/animals?status=Reserved", headers=auth_header(adopter))

    assert response.status_code == 403
    assert response.json()["error"] == "FORBIDDEN"


# --- Filters ---------------------------------------------------------------------------


def test_filter_by_species_ignores_case(client: TestClient, db_session: Session) -> None:
    shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    dog = make_animal(db_session, shelter=shelter, species="Dog")
    make_animal(db_session, shelter=shelter, species="Cat")
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.get("/api/animals?species=dog", headers=auth_header(adopter))

    assert response.status_code == 200
    assert ids(response) == {dog.id}


def test_filter_by_age_range_is_inclusive(client: TestClient, db_session: Session) -> None:
    shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    by_age = {}
    for age in (1, 3, 5, 8):
        animal = make_animal(db_session, shelter=shelter)
        animal.age_years = age
        by_age[age] = animal
    db_session.flush()
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.get("/api/animals?minAge=3&maxAge=5", headers=auth_header(adopter))

    assert response.status_code == 200
    assert ids(response) == {by_age[3].id, by_age[5].id}


def test_min_age_greater_than_max_age_returns_400(client: TestClient, db_session: Session) -> None:
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.get("/api/animals?minAge=5&maxAge=2", headers=auth_header(adopter))

    assert response.status_code == 400


def test_negative_age_returns_400(client: TestClient, db_session: Session) -> None:
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.get("/api/animals?minAge=-1", headers=auth_header(adopter))

    assert response.status_code == 400


def test_no_match_returns_empty_list(client: TestClient, db_session: Session) -> None:
    shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    make_animal(db_session, shelter=shelter, species="Cat")
    adopter = make_user(db_session, role=UserRole.ADOPTER)

    response = client.get("/api/animals?species=Parrot", headers=auth_header(adopter))

    assert response.status_code == 200
    assert response.json() == []


# --- Shelter Owner: own shelter, all statuses ------------------------------------------


def test_shelter_owner_sees_all_statuses_of_own_shelter_only(
    client: TestClient, db_session: Session
) -> None:
    owner = make_user(db_session, role=UserRole.SHELTER_OWNER)
    shelter = make_shelter(db_session, owner=owner, status=ShelterStatus.APPROVED)
    own = {
        make_animal(db_session, shelter=shelter, status=s).id
        for s in (AnimalStatus.AVAILABLE, AnimalStatus.RESERVED, AnimalStatus.ARCHIVED)
    }
    other_shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    make_animal(db_session, shelter=other_shelter)

    response = client.get("/api/animals", headers=auth_header(owner))

    assert response.status_code == 200
    assert ids(response) == own


def test_shelter_owner_can_filter_by_status(client: TestClient, db_session: Session) -> None:
    owner = make_user(db_session, role=UserRole.SHELTER_OWNER)
    shelter = make_shelter(db_session, owner=owner, status=ShelterStatus.APPROVED)
    reserved = make_animal(db_session, shelter=shelter, status=AnimalStatus.RESERVED)
    make_animal(db_session, shelter=shelter, status=AnimalStatus.AVAILABLE)

    response = client.get("/api/animals?status=Reserved", headers=auth_header(owner))

    assert response.status_code == 200
    assert ids(response) == {reserved.id}


def test_unapproved_shelter_owner_gets_403(client: TestClient, db_session: Session) -> None:
    owner = make_user(db_session, role=UserRole.SHELTER_OWNER)
    make_shelter(db_session, owner=owner, status=ShelterStatus.PENDING)

    response = client.get("/api/animals", headers=auth_header(owner))

    assert response.status_code == 403


# --- Admin: everything -----------------------------------------------------------------


def test_admin_sees_all_animals_in_all_statuses(client: TestClient, db_session: Session) -> None:
    first = make_shelter(db_session, status=ShelterStatus.APPROVED)
    second = make_shelter(db_session, status=ShelterStatus.APPROVED)
    expected = {
        make_animal(db_session, shelter=first, status=AnimalStatus.AVAILABLE).id,
        make_animal(db_session, shelter=second, status=AnimalStatus.ADOPTED).id,
    }
    admin = make_user(db_session, role=UserRole.ADMIN)

    response = client.get("/api/animals", headers=auth_header(admin))

    assert response.status_code == 200
    assert ids(response) == expected


def test_missing_token_returns_401(client: TestClient) -> None:
    response = client.get("/api/animals")

    assert response.status_code == 401
