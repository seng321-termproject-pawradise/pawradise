import pytest
from sqlalchemy import select

from app.core.errors import Conflict, Forbidden, NotFound, Unprocessable
from app.models import AnimalStatusHistory, ApplicationStatusHistory, User
from app.models.enums import AnimalStatus, ApplicationStatus
from app.services import application_service as service
from tests.factories import make_animal, make_application, make_shelter


@pytest.fixture
def setup(db_session):
    shelter = make_shelter(db_session)
    owner = db_session.get(User, shelter.owner_user_id)
    animal = make_animal(db_session, shelter)
    application = make_application(db_session, animal)
    db_session.commit()
    return shelter, owner, animal, application


def test_approve_reserves_animal_and_rejects_other_pending(db_session, setup):
    shelter, owner, animal, application = setup
    other1 = make_application(db_session, animal)
    other2 = make_application(db_session, animal)
    withdrawn = make_application(db_session, animal, status=ApplicationStatus.WITHDRAWN)
    db_session.commit()

    outcome = service.approve(db_session, shelter, owner, application.id)

    assert outcome.application.status == ApplicationStatus.APPROVED
    assert outcome.animal.status == AnimalStatus.RESERVED
    assert outcome.auto_rejected_ids == [other1.id, other2.id]
    assert other1.status == other2.status == ApplicationStatus.REJECTED
    assert withdrawn.status == ApplicationStatus.WITHDRAWN


def test_approve_records_every_status_change(db_session, setup):
    shelter, owner, animal, application = setup
    other = make_application(db_session, animal)
    db_session.commit()

    service.approve(db_session, shelter, owner, application.id)

    app_changes = db_session.scalars(select(ApplicationStatusHistory)).all()
    animal_changes = db_session.scalars(select(AnimalStatusHistory)).all()
    assert {(c.application_id, c.new_status) for c in app_changes} == {
        (application.id, ApplicationStatus.APPROVED),
        (other.id, ApplicationStatus.REJECTED),
    }
    assert [(c.previous_status, c.new_status) for c in animal_changes] == [
        (AnimalStatus.AVAILABLE, AnimalStatus.RESERVED)
    ]
    assert all(c.changed_by == owner.id for c in [*app_changes, *animal_changes])


def test_approve_unknown_application_returns_not_found(db_session, setup):
    shelter, owner, _, _ = setup
    with pytest.raises(NotFound):
        service.approve(db_session, shelter, owner, 9999)


def test_approve_animal_of_another_shelter_is_forbidden(db_session, setup):
    _, _, _, application = setup
    other_shelter = make_shelter(db_session)
    other_owner = db_session.get(User, other_shelter.owner_user_id)
    with pytest.raises(Forbidden):
        service.approve(db_session, other_shelter, other_owner, application.id)


@pytest.mark.parametrize(
    "status", [ApplicationStatus.APPROVED, ApplicationStatus.REJECTED, ApplicationStatus.WITHDRAWN]
)
def test_approve_not_pending_returns_conflict(db_session, setup, status):
    shelter, owner, _, application = setup
    application.status = status
    db_session.commit()
    with pytest.raises(Conflict, match="Pending"):
        service.approve(db_session, shelter, owner, application.id)


def test_approve_reserved_animal_returns_conflict(db_session, setup):
    shelter, owner, animal, application = setup
    animal.status = AnimalStatus.RESERVED
    db_session.commit()
    with pytest.raises(Conflict, match="already been reserved"):
        service.approve(db_session, shelter, owner, application.id)


@pytest.mark.parametrize("status", [AnimalStatus.ADOPTED, AnimalStatus.ARCHIVED])
def test_approve_unavailable_animal_returns_conflict(db_session, setup, status):
    shelter, owner, animal, application = setup
    animal.status = status
    db_session.commit()
    with pytest.raises(Conflict, match="not available"):
        service.approve(db_session, shelter, owner, application.id)


def test_dog_in_apartment_without_permission_returns_422(db_session):
    shelter = make_shelter(db_session)
    owner = db_session.get(User, shelter.owner_user_id)
    dog = make_animal(db_session, shelter, species="Dog")
    application = make_application(db_session, dog, lives_in_apartment=True)
    db_session.commit()

    with pytest.raises(Unprocessable, match="mandatory document"):
        service.approve(db_session, shelter, owner, application.id)
    assert application.status == ApplicationStatus.PENDING
    assert dog.status == AnimalStatus.AVAILABLE


def test_dog_in_apartment_with_permission_is_approved(db_session):
    shelter = make_shelter(db_session)
    owner = db_session.get(User, shelter.owner_user_id)
    dog = make_animal(db_session, shelter, species="Dog")
    application = make_application(
        db_session, dog, lives_in_apartment=True, document_types=["APARTMENT_PERMISSION"]
    )
    db_session.commit()

    outcome = service.approve(db_session, shelter, owner, application.id)
    assert outcome.application.status == ApplicationStatus.APPROVED


def test_cat_in_apartment_needs_no_permission(db_session, setup):
    shelter, owner, _, application = setup
    application.lives_in_apartment = True
    db_session.commit()
    assert service.approve(db_session, shelter, owner, application.id).animal.status == AnimalStatus.RESERVED


def test_adoption_limit_returns_422_and_changes_nothing(db_session, setup):
    shelter, owner, animal, application = setup
    adopter = db_session.get(User, application.adopter_id)
    for status in (AnimalStatus.RESERVED, AnimalStatus.RESERVED, AnimalStatus.ADOPTED):
        owned = make_animal(db_session, shelter, status=status)
        make_application(db_session, owned, adopter, status=ApplicationStatus.APPROVED)
    other = make_application(db_session, animal)
    db_session.commit()

    with pytest.raises(Unprocessable, match="three animals"):
        service.approve(db_session, shelter, owner, application.id)

    assert application.status == ApplicationStatus.PENDING
    assert other.status == ApplicationStatus.PENDING
    assert animal.status == AnimalStatus.AVAILABLE
    assert db_session.scalars(select(ApplicationStatusHistory)).all() == []


def test_adopter_with_two_animals_can_get_a_third(db_session, setup):
    shelter, owner, _, application = setup
    adopter = db_session.get(User, application.adopter_id)
    for _ in range(2):
        owned = make_animal(db_session, shelter, status=AnimalStatus.RESERVED)
        make_application(db_session, owned, adopter, status=ApplicationStatus.APPROVED)
    db_session.commit()

    assert service.approve(db_session, shelter, owner, application.id).application.status == ApplicationStatus.APPROVED


def test_reject_pending_application(db_session, setup):
    shelter, owner, animal, application = setup

    rejected = service.reject(db_session, shelter, owner, application.id)

    assert rejected.status == ApplicationStatus.REJECTED
    assert animal.status == AnimalStatus.AVAILABLE
    change = db_session.scalar(select(ApplicationStatusHistory))
    assert (change.previous_status, change.new_status) == (ApplicationStatus.PENDING, ApplicationStatus.REJECTED)


def test_reject_not_pending_returns_conflict(db_session, setup):
    shelter, owner, _, application = setup
    application.status = ApplicationStatus.WITHDRAWN
    db_session.commit()
    with pytest.raises(Conflict, match="rejected"):
        service.reject(db_session, shelter, owner, application.id)


def test_reject_animal_of_another_shelter_is_forbidden(db_session, setup):
    _, _, _, application = setup
    other_shelter = make_shelter(db_session)
    other_owner = db_session.get(User, other_shelter.owner_user_id)
    with pytest.raises(Forbidden):
        service.reject(db_session, other_shelter, other_owner, application.id)


def test_reject_unknown_application_returns_not_found(db_session, setup):
    shelter, owner, _, _ = setup
    with pytest.raises(NotFound):
        service.reject(db_session, shelter, owner, 9999)