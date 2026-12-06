from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
from threading import Event

import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.errors import Conflict
from app.models.animal import Animal
from app.models.application import Application
from app.models.enums import AnimalStatus, ApplicationStatus, ShelterStatus
from app.models.shelter_profile import ShelterProfile
from app.models.status_history import (
    AnimalStatusHistory,
    ApplicationStatusHistory,
)
from app.models.user import User
from app.repositories import admin_user_repository, user_repository
from app.services import admin_user_service
from tests.test_admin_user_mysql import mysql_engine as mysql_engine  # noqa: PLC0414
from tests.test_admin_user_mysql import mysql_records as mysql_records  # noqa: PLC0414


@pytest.fixture
def race_records(mysql_engine, mysql_records):
    ids = mysql_records

    with Session(mysql_engine) as db:
        shelter = db.get(ShelterProfile, ids["shelter"])
        shelter.status = ShelterStatus.APPROVED
        ids["owner"] = shelter.owner_user_id
        db.commit()

    try:
        yield ids
    finally:
        # The shared fixture cleans application history and other test rows.
        # Approval additionally creates animal history, which must go first.
        with Session(mysql_engine) as db:
            db.execute(
                delete(AnimalStatusHistory).where(
                    AnimalStatusHistory.animal_id == ids["animal"]
                )
            )
            db.commit()


@pytest.mark.skipif(
    find_spec("app.services.application_service") is None,
    reason="The integration test requires the US-14 approval service from #99.",
)
@pytest.mark.parametrize("iteration", range(20))
@pytest.mark.parametrize("first", ["ban", "approve"])
def test_ban_approval_order(
    mysql_engine, race_records, monkeypatch, first, iteration
):
    from app.services import application_service

    ids = race_records
    first_has_lock = Event()
    second_attempting_lock = Event()

    original_ban_lock = admin_user_repository.lock_user
    original_approval_lock = user_repository.get_for_update

    def coordinated_lock(original, action, db, user_id):
        if user_id != ids["adopter"]:
            return original(db, user_id)

        if action == first:
            result = original(db, user_id)
            first_has_lock.set()
            if not second_attempting_lock.wait(timeout=15):
                raise TimeoutError("Second worker did not reach the user lock.")
            return result

        second_attempting_lock.set()
        return original(db, user_id)

    def ban_lock(db, user_id):
        return coordinated_lock(original_ban_lock, "ban", db, user_id)

    def approval_lock(db, user_id):
        return coordinated_lock(
            original_approval_lock, "approve", db, user_id
        )

    monkeypatch.setattr(admin_user_repository, "lock_user", ban_lock)
    monkeypatch.setattr(user_repository, "get_for_update", approval_lock)

    def run_ban():
        with Session(mysql_engine, expire_on_commit=False) as db:
            user, rejected_ids = admin_user_service.ban_user(
                db, ids["adopter"], ids["admin"]
            )
            return {
                "status": 200,
                "banned": user.banned,
                "rejected_ids": rejected_ids,
            }

    def run_approval():
        with Session(mysql_engine, expire_on_commit=False) as db:
            shelter = db.get(ShelterProfile, ids["shelter"])
            owner = db.get(User, ids["owner"])
            try:
                result = application_service.approve(
                    db, shelter, owner, ids["application"]
                )
                return {
                    "status": 200,
                    "application_status": result.application.status,
                }
            except Conflict as exc:
                return {"status": exc.status, "message": exc.message}

    workers = {"ban": run_ban, "approve": run_approval}
    second = "approve" if first == "ban" else "ban"

    with ThreadPoolExecutor(max_workers=2) as executor:
        first_future = executor.submit(workers[first])
        if not first_has_lock.wait(timeout=15):
            raise TimeoutError("First worker did not acquire the user lock.")

        second_future = executor.submit(workers[second])
        results = {
            first: first_future.result(timeout=60),
            second: second_future.result(timeout=60),
        }

    assert results["ban"]["status"] == 200
    assert results["ban"]["banned"] is True

    with Session(mysql_engine) as db:
        user = db.get(User, ids["adopter"])
        application = db.get(Application, ids["application"])
        animal = db.get(Animal, ids["animal"])
        application_history = list(
            db.scalars(
                select(ApplicationStatusHistory).where(
                    ApplicationStatusHistory.application_id
                    == ids["application"]
                )
            )
        )
        animal_history = list(
            db.scalars(
                select(AnimalStatusHistory).where(
                    AnimalStatusHistory.animal_id == ids["animal"]
                )
            )
        )

        assert user.banned is True
        assert len(application_history) == 1
        entry = application_history[0]
        assert entry.previous_status == ApplicationStatus.PENDING

        if first == "ban":
            assert results["approve"]["status"] == 409
            assert results["approve"]["message"] == (
                "Only applications with status Pending can be approved."
            )
            assert results["ban"]["rejected_ids"] == [ids["application"]]
            assert application.status == ApplicationStatus.REJECTED
            assert animal.status == AnimalStatus.AVAILABLE
            assert entry.new_status == ApplicationStatus.REJECTED
            assert entry.changed_by == ids["admin"]
            assert animal_history == []
        else:
            assert results["approve"]["status"] == 200
            assert results["ban"]["rejected_ids"] == []
            assert application.status == ApplicationStatus.APPROVED
            assert animal.status == AnimalStatus.RESERVED
            assert entry.new_status == ApplicationStatus.APPROVED
            assert entry.changed_by == ids["owner"]
            assert len(animal_history) == 1
            assert animal_history[0].previous_status == AnimalStatus.AVAILABLE
            assert animal_history[0].new_status == AnimalStatus.RESERVED
            assert animal_history[0].changed_by == ids["owner"]
