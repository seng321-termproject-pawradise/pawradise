"""Small helpers that insert test data directly into the database."""

from itertools import count

from app.core.security import create_access_token
from app.models import Animal, AnimalImage, Application, ApplicationDocument, ShelterProfile, User
from app.models.enums import AnimalStatus, ApplicationStatus, ShelterStatus, UserRole

_ids = count(1)


def make_user(db, role=UserRole.ADOPTER, banned=False):
    n = next(_ids)
    user = User(
        full_name=f"User {n}",
        email=f"user{n}@example.com",
        password_hash="not-used",
        role=role,
        banned=banned,
    )
    db.add(user)
    db.flush()
    return user


def make_shelter(db, owner=None, status=ShelterStatus.APPROVED):
    owner = owner or make_user(db, role=UserRole.SHELTER_OWNER)
    shelter = ShelterProfile(
        owner_user_id=owner.id,
        name=f"Shelter of {owner.full_name}",
        address="Ankara",
        contact_email=f"shelter{owner.id}@example.com",
        phone="+90 312 000 00 00",
        status=status,
    )
    db.add(shelter)
    db.flush()
    return shelter


def make_animal(db, shelter, species="Cat", status=AnimalStatus.AVAILABLE):
    animal = Animal(
        shelter_id=shelter.id,
        name=f"Animal {next(_ids)}",
        species=species,
        breed="Mixed",
        age_years=2,
        gender="Female",
        status=status,
        images=[AnimalImage(url="https://images.example.com/animal.jpg")],
    )
    db.add(animal)
    db.flush()
    return animal


def make_application(
    db,
    animal,
    adopter=None,
    status=ApplicationStatus.PENDING,
    lives_in_apartment=False,
    document_types=(),
):
    adopter = adopter or make_user(db)
    application = Application(
        adopter_id=adopter.id,
        animal_id=animal.id,
        lives_in_apartment=lives_in_apartment,
        status=status,
        documents=[
            ApplicationDocument(type=t, url=f"https://docs.example.com/{t.lower()}.pdf")
            for t in document_types
        ],
    )
    db.add(application)
    db.flush()
    return application


def auth_header(user):
    """A valid bearer token for a user created by these factories."""
    return {"Authorization": f"Bearer {create_access_token(user.id, user.role.value)}"}