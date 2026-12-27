"""Archiving an animal rejects its Pending applications (issue D1, architecture 9.2)."""

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import AnimalStatus, ApplicationStatus, ShelterStatus, UserRole
from app.models.status_history import ApplicationStatusHistory
from tests.factories import auth_header, make_animal, make_application, make_shelter, make_user


def test_archive_rejects_pending_applications(client: TestClient, db_session: Session) -> None:
    owner = make_user(db_session, role=UserRole.SHELTER_OWNER)
    shelter = make_shelter(db_session, owner=owner, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=shelter, status=AnimalStatus.AVAILABLE)
    first = make_application(db_session, animal)
    second = make_application(db_session, animal)
    withdrawn = make_application(db_session, animal, status=ApplicationStatus.WITHDRAWN)

    response = client.post(f"/api/animals/{animal.id}/archive", headers=auth_header(owner))

    assert response.status_code == 200
    db_session.expire_all()
    assert first.status == ApplicationStatus.REJECTED
    assert second.status == ApplicationStatus.REJECTED
    assert withdrawn.status == ApplicationStatus.WITHDRAWN  # final statuses do not change

    history = db_session.scalars(
        select(ApplicationStatusHistory).where(
            ApplicationStatusHistory.application_id.in_([first.id, second.id])
        )
    ).all()
    assert len(history) == 2
    assert all(row.previous_status == ApplicationStatus.PENDING for row in history)
    assert all(row.new_status == ApplicationStatus.REJECTED for row in history)
    assert all(row.changed_by == owner.id for row in history)


def test_admin_archive_records_admin_as_changer(client: TestClient, db_session: Session) -> None:
    shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=shelter, status=AnimalStatus.AVAILABLE)
    application = make_application(db_session, animal)
    admin = make_user(db_session, role=UserRole.ADMIN)

    response = client.post(f"/api/animals/{animal.id}/archive", headers=auth_header(admin))

    assert response.status_code == 200
    db_session.expire_all()
    assert application.status == ApplicationStatus.REJECTED
    row = db_session.scalar(
        select(ApplicationStatusHistory).where(
            ApplicationStatusHistory.application_id == application.id
        )
    )
    assert row.changed_by == admin.id


def test_failed_archive_keeps_pending_applications(client: TestClient, db_session: Session) -> None:
    owner = make_user(db_session, role=UserRole.SHELTER_OWNER)
    make_shelter(db_session, owner=owner, status=ShelterStatus.APPROVED)
    other_shelter = make_shelter(db_session, status=ShelterStatus.APPROVED)
    animal = make_animal(db_session, shelter=other_shelter, status=AnimalStatus.AVAILABLE)
    application = make_application(db_session, animal)

    response = client.post(f"/api/animals/{animal.id}/archive", headers=auth_header(owner))

    assert response.status_code == 403
    db_session.expire_all()
    assert application.status == ApplicationStatus.PENDING
