import pytest
from sqlalchemy import event, select

from app.core.errors import Conflict, Forbidden, NotFound
from app.models.animal import Animal
from app.models.application import Application
from app.models.enums import ApplicationStatus, UserRole
from app.models.shelter_profile import ShelterProfile
from app.models.status_history import ApplicationStatusHistory
from app.models.user import User
from app.services import admin_user_service as service


@pytest.fixture
def records(db_session):
    users = {}
    for role in UserRole:
        user = User(
            full_name=f"Test {role.value}",
            email=f"{role.value.lower()}@example.com",
            password_hash="test-only",
            role=role,
        )
        db_session.add(user)
        users[role] = user
    db_session.flush()

    shelter = ShelterProfile(
        owner_user_id=users[UserRole.SHELTER_OWNER].id,
        name="Test Shelter",
        address="Ankara",
        contact_email="contact@example.com",
        phone="+90 312 555 00 00",
    )
    db_session.add(shelter)
    db_session.flush()

    applications = []
    for index, status in enumerate(ApplicationStatus):
        animal = Animal(
            shelter_id=shelter.id,
            name=f"Animal {index}",
            species="Cat",
            breed="Mixed",
            age_years=2,
            gender="Female",
        )
        db_session.add(animal)
        db_session.flush()

        application = Application(
            adopter_id=users[UserRole.ADOPTER].id,
            animal_id=animal.id,
            lives_in_apartment=False,
            status=status,
        )
        db_session.add(application)
        applications.append(application)

    db_session.commit()
    return users, applications


def test_ban_rejects_only_pending_and_records_admin(db_session, records):
    users, applications = records
    adopter = users[UserRole.ADOPTER]
    admin = users[UserRole.ADMIN]
    original = {item.id: item.status for item in applications}
    pending_ids = [
        item.id
        for item in applications
        if item.status == ApplicationStatus.PENDING
    ]

    user, rejected_ids = service.ban_user(db_session, adopter.id, admin.id)

    assert user.banned is True
    assert rejected_ids == sorted(pending_ids)
    for item in applications:
        db_session.refresh(item)
        expected = (
            ApplicationStatus.REJECTED
            if item.id in pending_ids
            else original[item.id]
        )
        assert item.status == expected

    history = list(db_session.scalars(select(ApplicationStatusHistory)))
    assert len(history) == len(pending_ids)
    for entry in history:
        assert entry.application_id in pending_ids
        assert entry.previous_status == ApplicationStatus.PENDING
        assert entry.new_status == ApplicationStatus.REJECTED
        assert entry.changed_by == admin.id


def test_unban_does_not_restore_applications(db_session, records):
    users, applications = records
    adopter = users[UserRole.ADOPTER]
    service.ban_user(db_session, adopter.id, users[UserRole.ADMIN].id)

    result = service.unban_user(db_session, adopter.id)

    assert result.banned is False
    for item in applications:
        db_session.refresh(item)
        assert item.status != ApplicationStatus.PENDING
    history = list(db_session.scalars(select(ApplicationStatusHistory)))
    assert len(history) == 1


def test_repeated_ban_returns_conflict(db_session, records):
    users, _ = records
    adopter = users[UserRole.ADOPTER]
    admin = users[UserRole.ADMIN]
    service.ban_user(db_session, adopter.id, admin.id)

    with pytest.raises(Conflict) as error:
        service.ban_user(db_session, adopter.id, admin.id)

    assert error.value.status == 409
    history = list(db_session.scalars(select(ApplicationStatusHistory)))
    assert len(history) == 1


def test_unban_active_user_returns_conflict(db_session, records):
    users, _ = records

    with pytest.raises(Conflict) as error:
        service.unban_user(db_session, users[UserRole.ADOPTER].id)

    assert error.value.status == 409


def test_admin_cannot_ban_self(db_session, records):
    users, _ = records
    admin = users[UserRole.ADMIN]

    with pytest.raises(Forbidden) as error:
        service.ban_user(db_session, admin.id, admin.id)

    assert error.value.status == 403
    assert error.value.message == "Admin accounts cannot be banned."
    db_session.refresh(admin)
    assert admin.banned is False


def test_admin_cannot_ban_another_admin(db_session, records):
    users, _ = records
    target = User(
        full_name="Other Admin",
        email="other-admin@example.com",
        password_hash="test-only",
        role=UserRole.ADMIN,
    )
    db_session.add(target)
    db_session.commit()

    with pytest.raises(Forbidden):
        service.ban_user(db_session, target.id, users[UserRole.ADMIN].id)

    db_session.refresh(target)
    assert target.banned is False


def test_ban_shelter_owner_leaves_applications_unchanged(db_session, records):
    users, applications = records
    original = {item.id: item.status for item in applications}

    owner, rejected_ids = service.ban_user(
        db_session,
        users[UserRole.SHELTER_OWNER].id,
        users[UserRole.ADMIN].id,
    )

    assert owner.banned is True
    assert rejected_ids == []
    for item in applications:
        db_session.refresh(item)
        assert item.status == original[item.id]
    assert list(db_session.scalars(select(ApplicationStatusHistory))) == []


@pytest.mark.parametrize("operation", ["ban", "unban"])
def test_unknown_user_returns_not_found(db_session, records, operation):
    users, _ = records

    with pytest.raises(NotFound):
        if operation == "ban":
            service.ban_user(db_session, 999999, users[UserRole.ADMIN].id)
        else:
            service.unban_user(db_session, 999999)


def test_history_failure_rolls_back_entire_ban(db_session, records):
    users, applications = records
    adopter = users[UserRole.ADOPTER]
    admin = users[UserRole.ADMIN]
    original = {item.id: item.status for item in applications}

    def fail_history(mapper, connection, target):
        raise RuntimeError("Simulated history write failure")

    event.listen(ApplicationStatusHistory, "before_insert", fail_history)
    try:
        with pytest.raises(RuntimeError, match="Simulated history"):
            service.ban_user(db_session, adopter.id, admin.id)
    finally:
        event.remove(ApplicationStatusHistory, "before_insert", fail_history)

    db_session.refresh(adopter)
    assert adopter.banned is False
    for item in applications:
        db_session.refresh(item)
        assert item.status == original[item.id]
    assert list(db_session.scalars(select(ApplicationStatusHistory))) == []