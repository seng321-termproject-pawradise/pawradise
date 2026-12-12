import pytest
from sqlalchemy import func, select

from app.models import AnimalStatusHistory, User
from app.models.enums import AnimalStatus, ApplicationStatus, ShelterStatus, UserRole
from app.services import handover_service
from tests.factories import auth_header, make_animal, make_application, make_shelter, make_user


@pytest.fixture
def data(db_session):
    """A Reserved animal of an approved shelter with one Approved application."""
    shelter = make_shelter(db_session)
    owner = db_session.get(User, shelter.owner_user_id)
    animal = make_animal(db_session, shelter, status=AnimalStatus.RESERVED)
    approved = make_application(db_session, animal, status=ApplicationStatus.APPROVED)
    db_session.commit()
    return {"shelter": shelter, "owner": owner, "animal": animal, "approved": approved}


def url(animal_id):
    return f"/api/animals/{animal_id}/handover"


def history_count(db):
    return db.scalar(select(func.count()).select_from(AnimalStatusHistory))


def test_handover_makes_the_animal_adopted(client, db_session, data):
    response = client.post(url(data["animal"].id), headers=auth_header(data["owner"]))

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == data["animal"].id
    assert body["status"] == "Adopted"
    assert body["ownerAdopterId"] == data["approved"].adopter_id
    assert body["imageUrls"] == ["https://images.example.com/animal.jpg"]


def test_handover_is_recorded_in_the_status_history(client, db_session, data):
    client.post(url(data["animal"].id), headers=auth_header(data["owner"]))

    entry = db_session.scalar(select(AnimalStatusHistory))
    assert entry.animal_id == data["animal"].id
    assert entry.previous_status == AnimalStatus.RESERVED
    assert entry.new_status == AnimalStatus.ADOPTED
    assert entry.changed_by == data["owner"].id


def test_approved_application_stays_approved(client, db_session, data):
    client.post(url(data["animal"].id), headers=auth_header(data["owner"]))

    db_session.refresh(data["approved"])
    assert data["approved"].status == ApplicationStatus.APPROVED


@pytest.mark.parametrize(
    "status", [AnimalStatus.AVAILABLE, AnimalStatus.ADOPTED, AnimalStatus.ARCHIVED]
)
def test_animal_not_reserved_returns_409_and_changes_nothing(client, db_session, data, status):
    animal = data["animal"]
    animal.status = status
    db_session.commit()

    response = client.post(url(animal.id), headers=auth_header(data["owner"]))

    assert response.status_code == 409
    assert response.json()["message"] == "Handover can only be recorded for a Reserved animal."
    db_session.refresh(animal)
    assert animal.status == status
    assert animal.owner_adopter_id is None
    assert history_count(db_session) == 0


def test_second_handover_returns_409(client, db_session, data):
    headers = auth_header(data["owner"])
    client.post(url(data["animal"].id), headers=headers)

    response = client.post(url(data["animal"].id), headers=headers)

    assert response.status_code == 409
    assert history_count(db_session) == 1


def test_reserved_animal_without_approved_application_returns_409(client, db_session, data):
    data["approved"].status = ApplicationStatus.WITHDRAWN
    db_session.commit()

    response = client.post(url(data["animal"].id), headers=auth_header(data["owner"]))

    assert response.status_code == 409
    db_session.refresh(data["animal"])
    assert data["animal"].status == AnimalStatus.RESERVED
    assert data["animal"].owner_adopter_id is None


def test_other_shelters_animal_returns_403(client, db_session, data):
    other_shelter = make_shelter(db_session)
    other_owner = db_session.get(User, other_shelter.owner_user_id)
    db_session.commit()

    response = client.post(url(data["animal"].id), headers=auth_header(other_owner))

    assert response.status_code == 403
    db_session.refresh(data["animal"])
    assert data["animal"].status == AnimalStatus.RESERVED


@pytest.mark.parametrize("shelter_status", [ShelterStatus.PENDING, ShelterStatus.REJECTED])
def test_shelter_not_approved_returns_403(client, db_session, data, shelter_status):
    data["shelter"].status = shelter_status
    db_session.commit()

    response = client.post(url(data["animal"].id), headers=auth_header(data["owner"]))

    assert response.status_code == 403


@pytest.mark.parametrize("role", [UserRole.ADOPTER, UserRole.ADMIN])
def test_other_roles_return_403(client, db_session, data, role):
    user = make_user(db_session, role=role)
    db_session.commit()

    response = client.post(url(data["animal"].id), headers=auth_header(user))

    assert response.status_code == 403


def test_without_token_returns_401(client, data):
    assert client.post(url(data["animal"].id)).status_code == 401


def test_unknown_animal_returns_404(client, data):
    response = client.post(url(9999), headers=auth_header(data["owner"]))

    assert response.status_code == 404
    assert response.json()["error"] == "NOT_FOUND"


def test_service_rolls_back_on_error(db_session, data):
    data["animal"].status = AnimalStatus.AVAILABLE
    db_session.commit()

    with pytest.raises(Exception, match="Reserved"):
        handover_service.record_handover(
            db_session, data["shelter"], data["owner"], data["animal"].id
        )

    assert not db_session.dirty and not db_session.new
    assert history_count(db_session) == 0
