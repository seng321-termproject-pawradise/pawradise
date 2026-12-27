"""K35 (OI-01): the Shelter Owner cancels the reservation of a Reserved animal."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Animal, AnimalStatusHistory, Application, ApplicationStatusHistory, User
from app.models.enums import AnimalStatus, ApplicationStatus, ShelterStatus, UserRole
from app.services import handover_service
from tests.factories import auth_header, make_animal, make_application, make_shelter, make_user

MESSAGE = "Only the reservation of a Reserved animal can be cancelled."


@pytest.fixture
def data(db_session):
    """A Reserved animal with one Approved and one automatically Rejected application."""
    shelter = make_shelter(db_session)
    owner = db_session.get(User, shelter.owner_user_id)
    animal = make_animal(db_session, shelter, status=AnimalStatus.RESERVED)
    approved = make_application(db_session, animal, status=ApplicationStatus.APPROVED)
    rejected = make_application(db_session, animal, status=ApplicationStatus.REJECTED)
    db_session.commit()
    return {
        "shelter": shelter,
        "owner": owner,
        "animal": animal,
        "approved": approved,
        "rejected": rejected,
    }


def url(animal_id):
    return f"/api/animals/{animal_id}/cancel-reservation"


def history_count(db):
    animal_rows = db.scalar(select(func.count()).select_from(AnimalStatusHistory))
    application_rows = db.scalar(select(func.count()).select_from(ApplicationStatusHistory))
    return animal_rows + application_rows


def test_cancel_makes_the_animal_available(client, db_session, data):
    response = client.post(url(data["animal"].id), headers=auth_header(data["owner"]))

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == data["animal"].id
    assert body["status"] == "Available"
    assert body["ownerAdopterId"] is None


def test_approved_application_becomes_rejected(client, db_session, data):
    client.post(url(data["animal"].id), headers=auth_header(data["owner"]))

    db_session.refresh(data["approved"])
    assert data["approved"].status == ApplicationStatus.REJECTED


def test_both_changes_are_recorded_in_the_status_history(client, db_session, data):
    client.post(url(data["animal"].id), headers=auth_header(data["owner"]))

    animal_entry = db_session.scalar(select(AnimalStatusHistory))
    assert animal_entry.animal_id == data["animal"].id
    assert animal_entry.previous_status == AnimalStatus.RESERVED
    assert animal_entry.new_status == AnimalStatus.AVAILABLE
    assert animal_entry.changed_by == data["owner"].id

    application_entry = db_session.scalar(select(ApplicationStatusHistory))
    assert application_entry.application_id == data["approved"].id
    assert application_entry.previous_status == ApplicationStatus.APPROVED
    assert application_entry.new_status == ApplicationStatus.REJECTED
    assert application_entry.changed_by == data["owner"].id
    assert history_count(db_session) == 2


def test_earlier_rejected_applications_do_not_change(client, db_session, data):
    client.post(url(data["animal"].id), headers=auth_header(data["owner"]))

    db_session.refresh(data["rejected"])
    assert data["rejected"].status == ApplicationStatus.REJECTED
    entries = db_session.scalars(select(ApplicationStatusHistory)).all()
    assert [entry.application_id for entry in entries] == [data["approved"].id]


def test_animal_can_be_applied_for_again(client, db_session, data):
    client.post(url(data["animal"].id), headers=auth_header(data["owner"]))
    adopter = db_session.get(User, data["rejected"].adopter_id)

    response = client.post(
        "/api/applications",
        headers=auth_header(adopter),
        json={"animalId": data["animal"].id, "livesInApartment": False, "documents": []},
    )

    assert response.status_code == 201
    assert response.json()["status"] == "Pending"


@pytest.mark.parametrize(
    "status", [AnimalStatus.AVAILABLE, AnimalStatus.ADOPTED, AnimalStatus.ARCHIVED]
)
def test_animal_not_reserved_returns_409_and_changes_nothing(client, db_session, data, status):
    animal = data["animal"]
    animal.status = status
    db_session.commit()

    response = client.post(url(animal.id), headers=auth_header(data["owner"]))

    assert response.status_code == 409
    assert response.json()["message"] == MESSAGE
    db_session.refresh(animal)
    db_session.refresh(data["approved"])
    assert animal.status == status
    assert data["approved"].status == ApplicationStatus.APPROVED
    assert history_count(db_session) == 0


def test_second_cancel_returns_409(client, db_session, data):
    headers = auth_header(data["owner"])
    client.post(url(data["animal"].id), headers=headers)

    response = client.post(url(data["animal"].id), headers=headers)

    assert response.status_code == 409
    assert history_count(db_session) == 2


def test_cancel_after_handover_returns_409(client, db_session, data):
    headers = auth_header(data["owner"])
    client.post(f"/api/animals/{data['animal'].id}/handover", headers=headers)

    response = client.post(url(data["animal"].id), headers=headers)

    assert response.status_code == 409
    db_session.refresh(data["animal"])
    assert data["animal"].status == AnimalStatus.ADOPTED


def test_reserved_animal_without_approved_application_returns_409(client, db_session, data):
    data["approved"].status = ApplicationStatus.WITHDRAWN
    db_session.commit()

    response = client.post(url(data["animal"].id), headers=auth_header(data["owner"]))

    assert response.status_code == 409
    db_session.refresh(data["animal"])
    assert data["animal"].status == AnimalStatus.RESERVED


def test_other_shelters_animal_returns_403(client, db_session, data):
    other_shelter = make_shelter(db_session)
    other_owner = db_session.get(User, other_shelter.owner_user_id)
    db_session.commit()

    response = client.post(url(data["animal"].id), headers=auth_header(other_owner))

    assert response.status_code == 403
    db_session.refresh(data["animal"])
    assert data["animal"].status == AnimalStatus.RESERVED
    assert history_count(db_session) == 0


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
        handover_service.cancel_reservation(
            db_session, data["shelter"], data["owner"], data["animal"].id
        )

    assert not db_session.dirty and not db_session.new
    assert history_count(db_session) == 0


def test_failure_after_the_first_write_rolls_back_both_changes(db_session, data, monkeypatch):
    """The application change and its history row are written to the database first; if the
    second history write fails, nothing of the cancellation may remain (one transaction)."""
    animal_id = data["animal"].id
    approved_id = data["approved"].id
    rejected_id = data["rejected"].id

    def failing_animal_history(*args, **kwargs):
        # Send the pending changes as SQL first, so the rollback has real writes to undo.
        db_session.flush()
        raise RuntimeError("history write failed")

    monkeypatch.setattr(
        handover_service.history_repository, "record_animal_change", failing_animal_history
    )

    with pytest.raises(RuntimeError, match="history write failed"):
        handover_service.cancel_reservation(db_session, data["shelter"], data["owner"], animal_id)

    # The service must have rolled back: no transaction may stay open.
    assert not db_session.in_transaction()

    # A fresh session reads the database state.
    with Session(db_session.get_bind()) as fresh:
        assert fresh.get(Animal, animal_id).status == AnimalStatus.RESERVED
        assert fresh.get(Application, approved_id).status == ApplicationStatus.APPROVED
        assert fresh.get(Application, rejected_id).status == ApplicationStatus.REJECTED
        assert history_count(fresh) == 0
