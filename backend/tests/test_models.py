from app.core.config import settings
from app.core.database import get_db
from app.models import (
    Animal,
    AnimalImage,
    AnimalStatus,
    AnimalStatusHistory,
    Application,
    ApplicationDocument,
    ApplicationStatus,
    ApplicationStatusHistory,
    ShelterProfile,
    ShelterStatus,
    User,
    UserRole,
)


def test_settings_have_defaults():
    assert settings.jwt_algorithm == "HS256"
    assert settings.access_token_expire_minutes == 30


def test_get_db_yields_and_closes_a_session():
    generator = get_db()
    session = next(generator)
    assert session.is_active
    generator.close()


def test_full_adoption_chain_is_stored(db_session):
    owner = User(full_name="Owner", email="owner@example.com", password_hash="x", role=UserRole.SHELTER_OWNER)
    adopter = User(full_name="Adopter", email="adopter@example.com", password_hash="x", role=UserRole.ADOPTER)
    db_session.add_all([owner, adopter])
    db_session.flush()

    shelter = ShelterProfile(
        owner_user_id=owner.id, name="Happy Paws", address="Ankara",
        contact_email="contact@example.com", phone="+90 312 555 01 23",
    )
    db_session.add(shelter)
    db_session.flush()

    animal = Animal(
        shelter_id=shelter.id, name="Milo", species="Dog", breed="Golden Retriever",
        age_years=2, gender="Male", images=[AnimalImage(url="https://example.com/milo.jpg")],
    )
    db_session.add(animal)
    db_session.flush()

    application = Application(
        adopter_id=adopter.id, animal_id=animal.id, lives_in_apartment=True,
        documents=[ApplicationDocument(type="APARTMENT_PERMISSION", url="https://example.com/permit.pdf")],
    )
    db_session.add(application)
    db_session.flush()

    db_session.add_all([
        AnimalStatusHistory(animal_id=animal.id, previous_status=None,
                            new_status=AnimalStatus.AVAILABLE, changed_by=owner.id),
        ApplicationStatusHistory(application_id=application.id, previous_status=None,
                                 new_status=ApplicationStatus.PENDING, changed_by=adopter.id),
    ])
    db_session.commit()

    assert adopter.banned is False
    assert shelter.status == ShelterStatus.PENDING
    assert animal.status == AnimalStatus.AVAILABLE
    assert animal.images[0].animal is animal
    assert application.status == ApplicationStatus.PENDING
    assert application.documents[0].type == "APARTMENT_PERMISSION"
    assert animal.created_at is not None
    