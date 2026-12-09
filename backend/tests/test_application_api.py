import pytest

from app.models import User
from app.models.enums import AnimalStatus, ApplicationStatus, ShelterStatus, UserRole
from tests.factories import auth_header, make_animal, make_application, make_shelter, make_user


@pytest.fixture
def data(db_session):
    shelter = make_shelter(db_session)
    owner = db_session.get(User, shelter.owner_user_id)
    animal = make_animal(db_session, shelter)
    application = make_application(db_session, animal)
    other = make_application(db_session, animal)
    db_session.commit()
    return {"shelter": shelter, "owner": owner, "animal": animal, "application": application, "other": other}


def test_approve_returns_approval_result(client, data):
    response = client.post(
        f"/api/applications/{data['application'].id}/approve", headers=auth_header(data["owner"])
    )

    assert response.status_code == 200
    body = response.json()
    assert body["application"]["status"] == "Approved"
    assert body["application"]["animalId"] == data["animal"].id
    assert body["animal"]["status"] == "Reserved"
    assert body["animal"]["imageUrls"] == ["https://images.example.com/animal.jpg"]
    assert body["autoRejectedApplicationIds"] == [data["other"].id]


def test_second_approval_for_same_animal_returns_409(client, data):
    headers = auth_header(data["owner"])
    client.post(f"/api/applications/{data['application'].id}/approve", headers=headers)

    response = client.post(f"/api/applications/{data['other'].id}/approve", headers=headers)

    assert response.status_code == 409
    assert response.json()["error"] == "CONFLICT"


def test_adoption_limit_returns_422(client, db_session, data):
    adopter = db_session.get(User, data["application"].adopter_id)
    for _ in range(3):
        owned = make_animal(db_session, data["shelter"], status=AnimalStatus.RESERVED)
        make_application(db_session, owned, adopter, status=ApplicationStatus.APPROVED)
    db_session.commit()

    response = client.post(
        f"/api/applications/{data['application'].id}/approve", headers=auth_header(data["owner"])
    )

    assert response.status_code == 422
    assert response.json()["error"] == "UNPROCESSABLE_CONTENT"


def test_reject_returns_application(client, data):
    response = client.post(
        f"/api/applications/{data['application'].id}/reject", headers=auth_header(data["owner"])
    )
    assert response.status_code == 200
    assert response.json()["status"] == "Rejected"


def test_unknown_application_returns_404(client, data):
    response = client.post("/api/applications/9999/approve", headers=auth_header(data["owner"]))
    assert response.status_code == 404


def test_adopter_cannot_approve(client, db_session, data):
    adopter = db_session.get(User, data["application"].adopter_id)
    response = client.post(
        f"/api/applications/{data['application'].id}/approve", headers=auth_header(adopter)
    )
    assert response.status_code == 403


def test_pending_shelter_cannot_approve(client, db_session, data):
    data["shelter"].status = ShelterStatus.PENDING
    db_session.commit()
    response = client.post(
        f"/api/applications/{data['application'].id}/approve", headers=auth_header(data["owner"])
    )
    assert response.status_code == 403


def test_approve_without_token_returns_401(client, data):
    response = client.post(f"/api/applications/{data['application'].id}/approve")
    assert response.status_code == 401


def test_shelter_owner_lists_only_own_animals_applications(client, db_session, data):
    other_shelter = make_shelter(db_session)
    make_application(db_session, make_animal(db_session, other_shelter))
    db_session.commit()

    response = client.get("/api/applications", headers=auth_header(data["owner"]))

    assert response.status_code == 200
    ids = {a["id"] for a in response.json()}
    assert ids == {data["application"].id, data["other"].id}


def test_list_filters_by_status_and_animal(client, db_session, data):
    second_animal = make_animal(db_session, data["shelter"])
    make_application(db_session, second_animal)
    data["other"].status = ApplicationStatus.WITHDRAWN
    db_session.commit()
    headers = auth_header(data["owner"])

    by_status = client.get("/api/applications", params={"status": "Pending"}, headers=headers).json()
    by_animal = client.get(
        "/api/applications", params={"animalId": data["animal"].id}, headers=headers
    ).json()

    assert data["other"].id not in {a["id"] for a in by_status}
    assert {a["animalId"] for a in by_animal} == {data["animal"].id}


def test_adopter_lists_only_own_applications(client, db_session, data):
    adopter = db_session.get(User, data["application"].adopter_id)

    response = client.get("/api/applications", headers=auth_header(adopter))

    assert [a["id"] for a in response.json()] == [data["application"].id]


def test_pending_shelter_cannot_list(client, db_session, data):
    data["shelter"].status = ShelterStatus.PENDING
    db_session.commit()
    response = client.get("/api/applications", headers=auth_header(data["owner"]))
    assert response.status_code == 403


def test_admin_cannot_list_applications(client, db_session):
    admin = make_user(db_session, role=UserRole.ADMIN)
    db_session.commit()
    response = client.get("/api/applications", headers=auth_header(admin))
    assert response.status_code == 403