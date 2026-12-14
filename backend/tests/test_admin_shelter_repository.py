import pytest

from app.models.enums import ShelterStatus, UserRole
from app.models.shelter_profile import ShelterProfile
from app.models.user import User
from app.repositories import admin_shelter_repository as repository


@pytest.fixture
def shelters(db_session):
    records = []

    for index, status in enumerate(ShelterStatus):
        owner = User(
            full_name=f"Owner {index}",
            email=f"owner{index}@example.com",
            password_hash="test-only",
            role=UserRole.SHELTER_OWNER,
        )
        db_session.add(owner)
        db_session.flush()

        shelter = ShelterProfile(
            owner_user_id=owner.id,
            name=f"Shelter {index}",
            address="Ankara",
            contact_email=f"shelter{index}@example.com",
            phone="+90 312 555 00 00",
            status=status,
        )
        db_session.add(shelter)
        records.append(shelter)

    db_session.commit()
    return {record.status: record for record in records}


def test_list_defaults_to_pending(db_session, shelters):
    result = repository.list_requests(db_session)

    assert [item.id for item in result] == [
        shelters[ShelterStatus.PENDING].id
    ]


@pytest.mark.parametrize("status", list(ShelterStatus))
def test_list_filters_by_status(db_session, shelters, status):
    result = repository.list_requests(db_session, status)

    assert [item.id for item in result] == [shelters[status].id]


def test_list_is_empty_without_requests(db_session):
    assert repository.list_requests(db_session) == []


def test_get_existing_shelter(db_session, shelters):
    expected = shelters[ShelterStatus.PENDING]

    assert repository.get_by_id(db_session, expected.id) is expected


def test_get_unknown_shelter(db_session):
    assert repository.get_by_id(db_session, 999999) is None


@pytest.mark.parametrize(
    "target",
    [ShelterStatus.APPROVED, ShelterStatus.REJECTED],
)
def test_pending_can_be_decided(db_session, shelters, target):
    shelter = shelters[ShelterStatus.PENDING]

    assert repository.transition_pending(db_session, shelter.id, target)
    db_session.commit()
    db_session.refresh(shelter)

    assert shelter.status == target


@pytest.mark.parametrize(
    "initial",
    [ShelterStatus.APPROVED, ShelterStatus.REJECTED],
)
@pytest.mark.parametrize(
    "target",
    [ShelterStatus.APPROVED, ShelterStatus.REJECTED],
)
def test_completed_decision_cannot_be_overwritten(
    db_session, shelters, initial, target
):
    shelter = shelters[initial]

    assert not repository.transition_pending(db_session, shelter.id, target)
    db_session.commit()
    db_session.refresh(shelter)

    assert shelter.status == initial


def test_unknown_shelter_is_not_updated(db_session):
    assert not repository.transition_pending(
        db_session, 999999, ShelterStatus.APPROVED
    )


def test_pending_is_not_a_valid_decision(db_session, shelters):
    shelter = shelters[ShelterStatus.PENDING]

    with pytest.raises(ValueError):
        repository.transition_pending(
            db_session, shelter.id, ShelterStatus.PENDING
        )

    db_session.refresh(shelter)
    assert shelter.status == ShelterStatus.PENDING


def test_decision_can_be_rolled_back(db_session, shelters):
    shelter = shelters[ShelterStatus.PENDING]

    assert repository.transition_pending(
        db_session, shelter.id, ShelterStatus.APPROVED
    )
    db_session.rollback()
    db_session.refresh(shelter)

    assert shelter.status == ShelterStatus.PENDING