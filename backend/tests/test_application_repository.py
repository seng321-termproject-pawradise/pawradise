from sqlalchemy import select

from app.models import AnimalStatusHistory, ApplicationStatusHistory
from app.models.enums import AnimalStatus, ApplicationStatus
from app.repositories import application_repository as repo
from app.repositories import history_repository
from tests.factories import make_animal, make_application, make_shelter, make_user


def test_lock_other_pending_returns_pending_only_in_id_order(db_session):
    shelter = make_shelter(db_session)
    animal = make_animal(db_session, shelter)
    chosen = make_application(db_session, animal)
    first = make_application(db_session, animal)
    make_application(db_session, animal, status=ApplicationStatus.WITHDRAWN)
    second = make_application(db_session, animal)
    other_animal = make_animal(db_session, shelter)
    make_application(db_session, other_animal)

    others = repo.lock_other_pending_for_animal(db_session, animal.id, exclude_id=chosen.id)

    assert [a.id for a in others] == [first.id, second.id]


def test_count_reserved_or_adopted_counts_only_approved_reserved_or_adopted(db_session):
    shelter = make_shelter(db_session)
    adopter = make_user(db_session)
    for status in (AnimalStatus.RESERVED, AnimalStatus.ADOPTED):
        animal = make_animal(db_session, shelter, status=status)
        make_application(db_session, animal, adopter, status=ApplicationStatus.APPROVED)
    # Not counted: a Pending application, and an approved animal that is Available again
    make_application(db_session, make_animal(db_session, shelter), adopter)
    available = make_animal(db_session, shelter, status=AnimalStatus.AVAILABLE)
    make_application(db_session, available, adopter, status=ApplicationStatus.APPROVED)

    assert repo.count_reserved_or_adopted(db_session, adopter.id) == 2


def test_history_rows_are_recorded(db_session):
    shelter = make_shelter(db_session)
    animal = make_animal(db_session, shelter)
    application = make_application(db_session, animal)

    history_repository.record_application_change(
        db_session, application.id, ApplicationStatus.PENDING, ApplicationStatus.APPROVED, shelter.owner_user_id
    )
    history_repository.record_animal_change(
        db_session, animal.id, AnimalStatus.AVAILABLE, AnimalStatus.RESERVED, shelter.owner_user_id
    )
    db_session.commit()

    app_change = db_session.scalar(select(ApplicationStatusHistory))
    animal_change = db_session.scalar(select(AnimalStatusHistory))
    assert (app_change.previous_status, app_change.new_status) == (ApplicationStatus.PENDING, ApplicationStatus.APPROVED)
    assert (animal_change.previous_status, animal_change.new_status) == (AnimalStatus.AVAILABLE, AnimalStatus.RESERVED)
    assert app_change.changed_by == shelter.owner_user_id

def test_pending_adopter_ids_returns_adopters_of_pending_applications(db_session):
    shelter = make_shelter(db_session)
    animal = make_animal(db_session, shelter)
    first = make_application(db_session, animal)
    second = make_application(db_session, animal)
    make_application(db_session, animal, status=ApplicationStatus.WITHDRAWN)
    make_application(db_session, make_animal(db_session, shelter))

    assert repo.pending_adopter_ids(db_session, animal.id) == {first.adopter_id, second.adopter_id}
