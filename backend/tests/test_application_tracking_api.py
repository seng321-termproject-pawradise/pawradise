"""US-13: GET /api/applications/{id} (detail with history) and POST .../withdraw."""

import pytest

from app.models import Application, ApplicationStatusHistory, User
from app.models.enums import ApplicationStatus, ShelterStatus, UserRole
from app.repositories import history_repository
from tests.factories import auth_header, make_animal, make_application, make_shelter, make_user


def assert_error(response, status):
    assert response.status_code == status
    body = response.json()
    assert body["status"] == status
    assert body["message"]


@pytest.fixture
def data(db_session):
    shelter = make_shelter(db_session)
    owner = db_session.get(User, shelter.owner_user_id)
    animal = make_animal(db_session, shelter)
    adopter = make_user(db_session)
    application = make_application(db_session, animal, adopter, document_types=("ID_CARD",))
    history_repository.record_application_change(
        db_session, application.id, None, ApplicationStatus.PENDING, adopter.id
    )
    db_session.commit()
    return {
        "shelter": shelter,
        "owner": owner,
        "animal": animal,
        "adopter": adopter,
        "app": application,
    }


def detail_url(application):
    return f"/api/applications/{application.id}"


def withdraw_url(application):
    return f"/api/applications/{application.id}/withdraw"


# ---------- GET /api/applications/{applicationId} ----------


def test_adopter_sees_own_application_with_history(client, data):
    response = client.get(detail_url(data["app"]), headers=auth_header(data["adopter"]))

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == data["app"].id
    assert body["animalId"] == data["animal"].id
    assert body["status"] == "Pending"
    assert body["documents"][0]["type"] == "ID_CARD"
    assert len(body["statusHistory"]) == 1
    first = body["statusHistory"][0]
    assert first["entityType"] == "APPLICATION"
    assert first["entityId"] == data["app"].id
    assert first["previousStatus"] is None
    assert first["newStatus"] == "Pending"
    assert first["changedBy"] == data["adopter"].id
    assert "changedAt" in first


def test_shelter_owner_sees_application_for_own_animal(client, data):
    response = client.get(detail_url(data["app"]), headers=auth_header(data["owner"]))

    assert response.status_code == 200
    assert response.json()["id"] == data["app"].id


def test_adopter_cannot_see_another_adopters_application(client, db_session, data):
    stranger = make_user(db_session)
    db_session.commit()

    assert_error(client.get(detail_url(data["app"]), headers=auth_header(stranger)), 403)


def test_owner_of_another_shelter_cannot_see_application(client, db_session, data):
    other_shelter = make_shelter(db_session)
    other_owner = db_session.get(User, other_shelter.owner_user_id)
    db_session.commit()

    assert_error(client.get(detail_url(data["app"]), headers=auth_header(other_owner)), 403)


def test_pending_shelter_owner_cannot_see_application(client, db_session, data):
    data["shelter"].status = ShelterStatus.PENDING
    db_session.commit()

    assert_error(client.get(detail_url(data["app"]), headers=auth_header(data["owner"])), 403)


def test_admin_cannot_see_application(client, db_session, data):
    admin = make_user(db_session, role=UserRole.ADMIN)
    db_session.commit()

    assert_error(client.get(detail_url(data["app"]), headers=auth_header(admin)), 403)


def test_unknown_application_returns_404(client, data):
    response = client.get("/api/applications/999999", headers=auth_header(data["adopter"]))

    assert_error(response, 404)


def test_detail_without_token_returns_401(client, data):
    assert_error(client.get(detail_url(data["app"])), 401)


# ---------- POST /api/applications/{applicationId}/withdraw ----------


def test_adopter_withdraws_pending_application(client, db_session, data):
    response = client.post(withdraw_url(data["app"]), headers=auth_header(data["adopter"]))

    assert response.status_code == 200
    assert response.json()["status"] == "Withdrawn"
    db_session.expire_all()
    assert db_session.get(Application, data["app"].id).status == ApplicationStatus.WITHDRAWN


def test_withdrawal_is_recorded_in_history(client, data):
    client.post(withdraw_url(data["app"]), headers=auth_header(data["adopter"]))

    history = client.get(detail_url(data["app"]), headers=auth_header(data["adopter"])).json()[
        "statusHistory"
    ]
    assert [(c["previousStatus"], c["newStatus"]) for c in history] == [
        (None, "Pending"),
        ("Pending", "Withdrawn"),
    ]
    assert history[-1]["changedBy"] == data["adopter"].id


@pytest.mark.parametrize(
    "status", [ApplicationStatus.APPROVED, ApplicationStatus.REJECTED, ApplicationStatus.WITHDRAWN]
)
def test_only_pending_can_be_withdrawn(client, db_session, data, status):
    # BR-03
    data["app"].status = status
    db_session.commit()

    response = client.post(withdraw_url(data["app"]), headers=auth_header(data["adopter"]))

    assert_error(response, 409)
    db_session.expire_all()
    assert db_session.get(Application, data["app"].id).status == status
    history = db_session.query(ApplicationStatusHistory).filter_by(application_id=data["app"].id)
    assert history.count() == 1  # nothing new recorded


def test_cannot_withdraw_another_adopters_application(client, db_session, data):
    stranger = make_user(db_session)
    db_session.commit()

    assert_error(client.post(withdraw_url(data["app"]), headers=auth_header(stranger)), 403)
    db_session.expire_all()
    assert db_session.get(Application, data["app"].id).status == ApplicationStatus.PENDING


@pytest.mark.parametrize("role", [UserRole.SHELTER_OWNER, UserRole.ADMIN])
def test_other_roles_cannot_withdraw(client, db_session, data, role):
    user = data["owner"] if role == UserRole.SHELTER_OWNER else make_user(db_session, role=role)
    db_session.commit()

    assert_error(client.post(withdraw_url(data["app"]), headers=auth_header(user)), 403)


def test_banned_adopter_cannot_withdraw(client, db_session, data):
    data["adopter"].banned = True
    db_session.commit()

    assert_error(client.post(withdraw_url(data["app"]), headers=auth_header(data["adopter"])), 403)


def test_withdraw_unknown_application_returns_404(client, data):
    headers = auth_header(data["adopter"])
    response = client.post("/api/applications/999999/withdraw", headers=headers)

    assert_error(response, 404)


def test_withdraw_without_token_returns_401(client, data):
    assert_error(client.post(withdraw_url(data["app"])), 401)


def test_withdrawn_application_still_appears_in_adopter_list(client, data):
    headers = auth_header(data["adopter"])
    client.post(withdraw_url(data["app"]), headers=headers)

    body = client.get("/api/applications", headers=headers).json()

    assert [(a["id"], a["status"]) for a in body] == [(data["app"].id, "Withdrawn")]
