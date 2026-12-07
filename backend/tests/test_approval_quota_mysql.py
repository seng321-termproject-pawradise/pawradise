"""US-14 concurrency on a real MySQL database (adapted from Efekan's QA tests).

1. Scenario 4 (BR-08): two approvals for the same adopter arrive at the same time; the
   adopter already has two Reserved/Adopted animals. Exactly one may succeed, the other gets 422.
2. NFR-08 (FR-19, BR-02): two approvals for the same animal arrive at the same time.
   Exactly one may succeed; the other application is auto-rejected and its approval gets 409.

Runs only when QA14_MYSQL_URL points to a dedicated local test database, for example:
    mysql+pymysql://root:root@127.0.0.1:3309/pawradise_qa14
"""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.database import Base
from app.core.errors import Conflict, Unprocessable
from app.models import (
    Animal,
    AnimalStatusHistory,
    Application,
    ApplicationStatusHistory,
    ShelterProfile,
    User,
)
from app.models.enums import AnimalStatus, ApplicationStatus, ShelterStatus, UserRole
from app.services import application_service


@pytest.fixture(scope="module")
def mysql_engine():
    database_url = os.getenv("QA14_MYSQL_URL")
    if not database_url:
        pytest.skip("Set QA14_MYSQL_URL to run the MySQL concurrency tests.")
    url = make_url(database_url)
    if url.get_backend_name() != "mysql" or url.host != "127.0.0.1" or not str(url.database).endswith("_qa14"):
        pytest.fail("Use only a dedicated local *_qa14 MySQL database.")
    engine = create_engine(
        url,
        pool_pre_ping=True,
        pool_size=20,
        max_overflow=0,
        pool_timeout=60,
    )
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def records(mysql_engine):
    unique = uuid4().hex[:8]
    with Session(mysql_engine, expire_on_commit=False) as db:
        owner = User(full_name="Owner", email=f"owner-{unique}@example.com", password_hash="x", role=UserRole.SHELTER_OWNER)
        adopter = User(full_name="Adopter", email=f"adopter-{unique}@example.com", password_hash="x", role=UserRole.ADOPTER)
        db.add_all([owner, adopter])
        db.flush()
        shelter = ShelterProfile(
            owner_user_id=owner.id,
            name="QA14 Shelter",
            address="Ankara",
            contact_email=f"shelter-{unique}@example.com",
            phone="+90 312 000 00 00",
            status=ShelterStatus.APPROVED,
        )
        db.add(shelter)
        db.flush()

        def animal_with_application(status, application_status):
            animal = Animal(
                shelter_id=shelter.id, name="QA14 Cat", species="Cat", breed="Mixed",
                age_years=2, gender="Female", status=status,
            )
            db.add(animal)
            db.flush()
            application = Application(
                adopter_id=adopter.id, animal_id=animal.id,
                lives_in_apartment=False, status=application_status,
            )
            db.add(application)
            db.flush()
            return animal, application

        # The adopter already has two animals that count toward BR-08 ...
        owned = [
            animal_with_application(AnimalStatus.RESERVED, ApplicationStatus.APPROVED),
            animal_with_application(AnimalStatus.ADOPTED, ApplicationStatus.APPROVED),
        ]
         # ... and two Pending applications for two different Available animals.
        pending = [
            animal_with_application(AnimalStatus.AVAILABLE, ApplicationStatus.PENDING),
            animal_with_application(AnimalStatus.AVAILABLE, ApplicationStatus.PENDING),
        ]
        db.commit()
        ids = {
            "shelter": shelter.id,
            "owner": owner.id,
            "users": [owner.id, adopter.id],
            "animals": [a.id for a, _ in owned + pending],
            "applications": [app.id for _, app in owned + pending],
            "pending": [app.id for _, app in pending],
        }

    yield ids

    with Session(mysql_engine) as db:
        db.execute(delete(ApplicationStatusHistory).where(ApplicationStatusHistory.application_id.in_(ids["applications"])))
        db.execute(delete(AnimalStatusHistory).where(AnimalStatusHistory.animal_id.in_(ids["animals"])))
        db.execute(delete(Application).where(Application.id.in_(ids["applications"])))
        db.execute(delete(Animal).where(Animal.id.in_(ids["animals"])))
        db.execute(delete(ShelterProfile).where(ShelterProfile.id == ids["shelter"]))
        db.execute(delete(User).where(User.id.in_(ids["users"])))
        db.commit()


@pytest.mark.parametrize("iteration", range(100))
def test_concurrent_approvals_respect_adoption_limit(mysql_engine, records, iteration):
    barrier = Barrier(2, timeout=15)

    def approve(application_id):
        with Session(mysql_engine, expire_on_commit=False) as db:
            # Like a real request: the user and shelter are read first (this starts the
            # transaction and its snapshot), then both requests approve at the same time.
            shelter = db.get(ShelterProfile, records["shelter"])
            owner = db.get(User, records["owner"])
            barrier.wait()
            try:
                application_service.approve(db, shelter, owner, application_id)
                return 200
            except (Conflict, Unprocessable) as error:
                return error.status

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(approve, records["pending"]))

    with Session(mysql_engine) as db:
        animals = db.scalars(select(Animal).where(Animal.id.in_(records["animals"]))).all()
        counted = sum(a.status in (AnimalStatus.RESERVED, AnimalStatus.ADOPTED) for a in animals)
        statuses = sorted(db.get(Application, i).status.value for i in records["pending"])

    assert sorted(results) == [200, 422], f"results={results}, Reserved+Adopted={counted}"
    assert counted == 3
    assert statuses == ["Approved", "Pending"]


@pytest.fixture
def same_animal_records(mysql_engine):
        """One Available animal with 20 Pending applications from different adopters."""
    unique = uuid4().hex[:8]
    with Session(mysql_engine, expire_on_commit=False) as db:
        owner = User(full_name="Owner", email=f"owner-{unique}@example.com", password_hash="x", role=UserRole.SHELTER_OWNER)
        adopters = [
            User(full_name=f"Adopter {n}", email=f"adopter{n}-{unique}@example.com", password_hash="x", role=UserRole.ADOPTER)
            for n in range(20)
        ]
        db.add_all([owner, *adopters])
        db.flush()
        shelter = ShelterProfile(
            owner_user_id=owner.id,
            name="QA14 Shelter",
            address="Ankara",
            contact_email=f"shelter-{unique}@example.com",
            phone="+90 312 000 00 00",
            status=ShelterStatus.APPROVED,
        )
        db.add(shelter)
        db.flush()
        animal = Animal(
            shelter_id=shelter.id, name="QA14 Cat", species="Cat", breed="Mixed",
            age_years=2, gender="Female", status=AnimalStatus.AVAILABLE,
        )
        db.add(animal)
        db.flush()
        applications = [
            Application(adopter_id=a.id, animal_id=animal.id, lives_in_apartment=False, status=ApplicationStatus.PENDING)
            for a in adopters
        ]
        db.add_all(applications)
        db.commit()
        ids = {
            "shelter": shelter.id,
            "owner": owner.id,
            "users": [owner.id, *[a.id for a in adopters]],
            "animal": animal.id,
            "applications": [a.id for a in applications],
        }

    yield ids

    with Session(mysql_engine) as db:
        db.execute(delete(ApplicationStatusHistory).where(ApplicationStatusHistory.application_id.in_(ids["applications"])))
        db.execute(delete(AnimalStatusHistory).where(AnimalStatusHistory.animal_id == ids["animal"]))
        db.execute(delete(Application).where(Application.id.in_(ids["applications"])))
        db.execute(delete(Animal).where(Animal.id == ids["animal"]))
        db.execute(delete(ShelterProfile).where(ShelterProfile.id == ids["shelter"]))
        db.execute(delete(User).where(User.id.in_(ids["users"])))
        db.commit()


@pytest.mark.parametrize("iteration", range(100))
def test_concurrent_approvals_for_same_animal(
    mysql_engine, same_animal_records, iteration, monkeypatch
):
    records = same_animal_records
    request_count = 20
    barrier = Barrier(request_count, timeout=60)
    lock_barrier = Barrier(request_count, timeout=60)

    original_lock_users = application_service._lock_users

    def synchronized_lock_users(db, user_ids):
        # Every approval must reach the locking phase before any proceeds.
        lock_barrier.wait()
        return original_lock_users(db, user_ids)

    monkeypatch.setattr(
        application_service, "_lock_users", synchronized_lock_users
    )

    def approve(application_id):
        with Session(mysql_engine, expire_on_commit=False) as db:
            shelter = db.get(ShelterProfile, records["shelter"])
            owner = db.get(User, records["owner"])
            barrier.wait()
            try:
                application_service.approve(db, shelter, owner, application_id)
                return 200
            except Conflict as error:
                return error.status

    with ThreadPoolExecutor(max_workers=request_count) as executor:
        results = list(executor.map(approve, records["applications"]))

    with Session(mysql_engine) as db:
        animal = db.get(Animal, records["animal"])
        applications = list(
            db.scalars(
                select(Application).where(
                    Application.id.in_(records["applications"])
                )
            )
        )
        animal_changes = list(
            db.scalars(
                select(AnimalStatusHistory).where(
                    AnimalStatusHistory.animal_id == records["animal"]
                )
            )
        )
        application_changes = list(
            db.scalars(
                select(ApplicationStatusHistory).where(
                    ApplicationStatusHistory.application_id.in_(
                        records["applications"]
                    )
                )
            )
        )

        assert sorted(results) == [200] + [409] * 19, results
        assert animal.status == AnimalStatus.RESERVED
        assert animal.owner_adopter_id is None
        assert len(applications) == 20
        assert sum(
            app.status == ApplicationStatus.APPROVED
            for app in applications
        ) == 1
        assert sum(
            app.status == ApplicationStatus.REJECTED
            for app in applications
        ) == 19

        assert len(animal_changes) == 1
        change = animal_changes[0]
        assert change.previous_status == AnimalStatus.AVAILABLE
        assert change.new_status == AnimalStatus.RESERVED
        assert change.changed_by == records["owner"]
        assert change.changed_at is not None

        assert len(application_changes) == 20
        assert {
            change.application_id for change in application_changes
        } == set(records["applications"])

        final_statuses = {
            app.id: app.status for app in applications
        }
        for change in application_changes:
            assert change.previous_status == ApplicationStatus.PENDING
            assert change.new_status == final_statuses[change.application_id]
            assert change.changed_by == records["owner"]
            assert change.changed_at is not None
            