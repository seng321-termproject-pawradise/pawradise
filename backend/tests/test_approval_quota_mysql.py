from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.errors import Conflict, Unprocessable
from app.models.animal import Animal
from app.models.application import Application
from app.models.enums import AnimalStatus, ApplicationStatus, ShelterStatus
from app.models.shelter_profile import ShelterProfile
from app.models.status_history import (
    AnimalStatusHistory,
    ApplicationStatusHistory,
)
from app.models.user import User
from app.services import application_service
from tests.test_admin_user_mysql import mysql_engine as mysql_engine  # noqa: PLC0414
from tests.test_admin_user_mysql import mysql_records as mysql_records  # noqa: PLC0414


@pytest.fixture
def quota_records(mysql_engine, mysql_records):
    ids = dict(mysql_records)
    extra_animal_ids = []
    extra_application_ids = []

    with Session(mysql_engine, expire_on_commit=False) as db:
        shelter = db.get(ShelterProfile, ids["shelter"])
        shelter.status = ShelterStatus.APPROVED
        ids["owner"] = shelter.owner_user_id

        for index, status in enumerate(
            [
                AnimalStatus.RESERVED,
                AnimalStatus.ADOPTED,
                AnimalStatus.AVAILABLE,
            ]
        ):
            animal = Animal(
                shelter_id=shelter.id,
                name=f"Quota Cat {index}",
                species="Cat",
                breed="Mixed",
                age_years=2,
                gender="Female",
                status=status,
                owner_adopter_id=(
                    ids["adopter"] if status == AnimalStatus.ADOPTED else None
                ),
            )
            db.add(animal)
            db.flush()
            extra_animal_ids.append(animal.id)

            application = Application(
                adopter_id=ids["adopter"],
                animal_id=animal.id,
                lives_in_apartment=False,
                status=(
                    ApplicationStatus.PENDING
                    if status == AnimalStatus.AVAILABLE
                    else ApplicationStatus.APPROVED
                ),
            )
            db.add(application)
            db.flush()
            extra_application_ids.append(application.id)

        db.commit()

    ids["pending_applications"] = [
        ids["application"],
        extra_application_ids[-1],
    ]
    ids["all_animals"] = [ids["animal"], *extra_animal_ids]

    try:
        yield ids
    finally:
        with Session(mysql_engine) as db:
            db.execute(
                delete(ApplicationStatusHistory).where(
                    ApplicationStatusHistory.application_id.in_(
                        [ids["application"], *extra_application_ids]
                    )
                )
            )
            db.execute(
                delete(AnimalStatusHistory).where(
                    AnimalStatusHistory.animal_id.in_(ids["all_animals"])
                )
            )
            db.execute(
                delete(Application).where(
                    Application.id.in_(extra_application_ids)
                )
            )
            db.execute(
                delete(Animal).where(Animal.id.in_(extra_animal_ids))
            )
            db.commit()


@pytest.mark.parametrize("iteration", range(100))
def test_concurrent_approvals_preserve_quota(
    mysql_engine, quota_records, iteration
):
    ids = quota_records
    barrier = Barrier(2, timeout=15)

    def approve(application_id):
        with Session(mysql_engine, expire_on_commit=False) as db:
            # Both requests read before either starts the approval operation.
            shelter = db.get(ShelterProfile, ids["shelter"])
            owner = db.get(User, ids["owner"])
            barrier.wait()

            try:
                application_service.approve(
                    db, shelter, owner, application_id
                )
                return 200
            except (Conflict, Unprocessable) as exc:
                return exc.status

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(approve, application_id)
            for application_id in ids["pending_applications"]
        ]
        results = [future.result(timeout=60) for future in futures]

    with Session(mysql_engine) as db:
        animals = list(
            db.scalars(
                select(Animal).where(Animal.id.in_(ids["all_animals"]))
            )
        )
        total = sum(
            animal.status in (AnimalStatus.RESERVED, AnimalStatus.ADOPTED)
            for animal in animals
        )
        pending_pair = [
            db.get(Application, application_id)
            for application_id in ids["pending_applications"]
        ]
        application_history = list(
            db.scalars(
                select(ApplicationStatusHistory).where(
                    ApplicationStatusHistory.application_id.in_(
                        ids["pending_applications"]
                    )
                )
            )
        )
        animal_history = list(
            db.scalars(
                select(AnimalStatusHistory).where(
                    AnimalStatusHistory.animal_id.in_(ids["all_animals"])
                )
            )
        )

        assert sorted(results) == [200, 422], (
            f"Service results: {results}; Reserved + Adopted: {total}"
        )
        assert total == 3
        assert sorted(item.status.value for item in pending_pair) == [
            "Approved",
            "Pending",
        ]

        winner = next(
            item
            for item in pending_pair
            if item.status == ApplicationStatus.APPROVED
        )
        loser = next(
            item
            for item in pending_pair
            if item.status == ApplicationStatus.PENDING
        )
        assert db.get(Animal, winner.animal_id).status == AnimalStatus.RESERVED
        assert db.get(Animal, loser.animal_id).status == AnimalStatus.AVAILABLE

        assert len(application_history) == 1
        assert application_history[0].application_id == winner.id
        assert application_history[0].previous_status == ApplicationStatus.PENDING
        assert application_history[0].new_status == ApplicationStatus.APPROVED
        assert application_history[0].changed_by == ids["owner"]

        assert len(animal_history) == 1
        assert animal_history[0].animal_id == winner.animal_id
        assert animal_history[0].previous_status == AnimalStatus.AVAILABLE
        assert animal_history[0].new_status == AnimalStatus.RESERVED
        assert animal_history[0].changed_by == ids["owner"]