import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, delete
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.database import Base
from app.core.errors import Conflict
from app.models.enums import ShelterStatus, UserRole
from app.models.shelter_profile import ShelterProfile
from app.models.user import User
from app.services import admin_shelter_service as service


@pytest.fixture(scope="module")
def mysql_engine():
    database_url = os.getenv("QA93_MYSQL_URL")
    if not database_url:
        pytest.skip("Set QA93_MYSQL_URL to run the MySQL concurrency tests.")

    url = make_url(database_url)
    if (
        url.get_backend_name() != "mysql"
        or url.host != "127.0.0.1"
        or url.port != 3307
        or url.database != "pawradise_qa93"
    ):
        pytest.fail("Use only the dedicated local QA93 MySQL database.")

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
def mysql_shelter(mysql_engine):
    with Session(mysql_engine, expire_on_commit=False) as db:
        owner = User(
            full_name="Concurrency Test Owner",
            email=f"qa93-{uuid4().hex}@example.com",
            password_hash="test-only",
            role=UserRole.SHELTER_OWNER,
        )
        db.add(owner)
        db.flush()

        shelter = ShelterProfile(
            owner_user_id=owner.id,
            name="QA93 Test Shelter",
            address="Ankara",
            contact_email="qa93@example.com",
            phone="+90 312 555 00 00",
            status=ShelterStatus.PENDING,
        )
        db.add(shelter)
        db.commit()
        shelter_id = shelter.id
        owner_id = owner.id

    try:
        yield shelter_id
    finally:
        with Session(mysql_engine) as db:
            db.execute(
                delete(ShelterProfile).where(ShelterProfile.id == shelter_id)
            )
            db.execute(delete(User).where(User.id == owner_id))
            db.commit()


@pytest.mark.parametrize("iteration", range(20))
@pytest.mark.parametrize(
    ("first", "second"),
    [
        (ShelterStatus.APPROVED, ShelterStatus.REJECTED),
        (ShelterStatus.APPROVED, ShelterStatus.APPROVED),
        (ShelterStatus.REJECTED, ShelterStatus.REJECTED),
    ],
)
def test_concurrent_decisions(
    mysql_engine, mysql_shelter, first, second, iteration
):
    barrier = Barrier(2, timeout=15)

    def decide(target):
        with Session(mysql_engine, expire_on_commit=False) as db:
            # Establish separate connections before releasing both workers.
            db.connection()
            barrier.wait()
            try:
                result = service.decide(db, mysql_shelter, target)
                return 200, result.status
            except Conflict as exc:
                return exc.status, None

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(decide, first),
            executor.submit(decide, second),
        ]
        results = [future.result(timeout=60) for future in futures]

    assert sorted(code for code, _ in results) == [200, 409]
    winning_status = next(status for code, status in results if code == 200)

    with Session(mysql_engine) as db:
        stored = db.get(ShelterProfile, mysql_shelter)
        assert stored is not None
        assert stored.status == winning_status