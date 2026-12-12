import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.database import Base
from app.core.errors import Conflict
from app.models.animal import Animal
from app.models.application import Application
from app.models.enums import ApplicationStatus, UserRole
from app.models.shelter_profile import ShelterProfile
from app.models.status_history import ApplicationStatusHistory
from app.models.user import User
from app.services import admin_user_service as service


@pytest.fixture(scope="module")
def mysql_engine():
    database_url = os.getenv("QA95_MYSQL_URL")
    if not database_url:
        pytest.skip("Set QA95_MYSQL_URL to run MySQL tests.")

    url = make_url(database_url)
    if (
        url.get_backend_name() != "mysql"
        or url.host != "127.0.0.1"
        or url.port != 3308
        or url.database != "pawradise_qa95"
    ):
        pytest.fail("Use only the dedicated local QA95 MySQL database.")

    engine = create_engine(
        url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 10},
    )
    try:
        Base.metadata.create_all(engine)
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def mysql_records(mysql_engine):
    unique = uuid4().hex
    with Session(mysql_engine, expire_on_commit=False) as db:
        users = {}
        for role in UserRole:
            user = User(
                full_name=f"Test {role.value}",
                email=f"{role.value}-{unique}@example.com",
                password_hash="test-only",
                role=role,
            )
            db.add(user)
            users[role] = user
        db.flush()

        shelter = ShelterProfile(
            owner_user_id=users[UserRole.SHELTER_OWNER].id,
            name="QA95 Shelter",
            address="Ankara",
            contact_email="qa95@example.com",
            phone="+90 312 555 00 00",
        )
        db.add(shelter)
        db.flush()

        animal = Animal(
            shelter_id=shelter.id,
            name="Test Cat",
            species="Cat",
            breed="Mixed",
            age_years=2,
            gender="Female",
        )
        db.add(animal)
        db.flush()

        application = Application(
            adopter_id=users[UserRole.ADOPTER].id,
            animal_id=animal.id,
            lives_in_apartment=False,
            status=ApplicationStatus.PENDING,
        )
        db.add(application)
        db.commit()

        ids = {
            "admin": users[UserRole.ADMIN].id,
            "adopter": users[UserRole.ADOPTER].id,
            "users": [user.id for user in users.values()],
            "shelter": shelter.id,
            "animal": animal.id,
            "application": application.id,
        }

    try:
        yield ids
    finally:
        with Session(mysql_engine) as db:
            db.execute(
                delete(ApplicationStatusHistory).where(
                    ApplicationStatusHistory.application_id
                    == ids["application"]
                )
            )
            db.execute(
                delete(Application).where(Application.id == ids["application"])
            )
            db.execute(delete(Animal).where(Animal.id == ids["animal"]))
            db.execute(
                delete(ShelterProfile).where(
                    ShelterProfile.id == ids["shelter"]
                )
            )
            db.execute(delete(User).where(User.id.in_(ids["users"])))
            db.commit()


@pytest.mark.parametrize("iteration", range(20))
@pytest.mark.parametrize("action", ["ban", "unban"])
def test_concurrent_same_action(
    mysql_engine, mysql_records, action, iteration
):
    ids = mysql_records

    if action == "unban":
        with Session(mysql_engine) as db:
            db.get(User, ids["adopter"]).banned = True
            db.get(Application, ids["application"]).status = (
                ApplicationStatus.REJECTED
            )
            db.commit()

    barrier = Barrier(2, timeout=15)

    def perform_action():
        with Session(mysql_engine, expire_on_commit=False) as db:
            db.connection()
            barrier.wait()
            try:
                if action == "ban":
                    _, rejected_ids = service.ban_user(
                        db, ids["adopter"], ids["admin"]
                    )
                    return 200, rejected_ids

                service.unban_user(db, ids["adopter"])
                return 200, []
            except Conflict as exc:
                return exc.status, []

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(perform_action) for _ in range(2)]
        results = [future.result(timeout=60) for future in futures]

    assert sorted(code for code, _ in results) == [200, 409]

    with Session(mysql_engine) as db:
        user = db.get(User, ids["adopter"])
        application = db.get(Application, ids["application"])
        history = list(
            db.scalars(
                select(ApplicationStatusHistory).where(
                    ApplicationStatusHistory.application_id
                    == ids["application"]
                )
            )
        )

        assert user.banned == (action == "ban")
        assert application.status == ApplicationStatus.REJECTED

        if action == "ban":
            successful_ids = next(
                rejected for code, rejected in results if code == 200
            )
            assert successful_ids == [ids["application"]]
            assert len(history) == 1
            assert history[0].previous_status == ApplicationStatus.PENDING
            assert history[0].new_status == ApplicationStatus.REJECTED
            assert history[0].changed_by == ids["admin"]
        else:
            assert history == []