"""Final demo (28 December): load the background data before the live demo.

The live steps of docs/14-demo-scenario.md (applying, the BR-06 error, approval with
automatic rejection, handover, cancel reservation (K35), ban and recovery) stay live.
This script only creates what would take too long to type during the 10 minutes:
an Approved shelter with four animals, a Pending shelter registration for the Admin,
three Adopter accounts, a Pending application for the ban step and a Reserved animal
for the cancel step.

Run it once on an empty stack, before the jury arrives:
    docker compose up --build -d --wait
    python qa/demo_setup.py

It uses only the public API (no database access), so every record also gets its
status history. It signs in as the Admin with ADMIN_EMAIL / ADMIN_PASSWORD from the
environment; use the values Docker Compose reads from .env. It refuses to run if the
database already contains animals. To start again from an empty database, use
`docker compose down -v` (this deletes all data in the mysql_data volume).
"""

import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("PAWRADISE_URL", "http://localhost").rstrip("/") + "/api"
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "change-me-admin")
PASSWORD = "Demo12345"
IMAGE = "https://placehold.co/600x400.png"
PERMISSION = "https://example.com/documents/apartment-permission.pdf"


def call(method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data=data, method=method)
    request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            text = response.read().decode()
            return json.loads(text) if text else None
    except urllib.error.HTTPError as error:
        sys.exit(f"{method} {path} -> {error.code}: {error.read().decode()}")
    except urllib.error.URLError as error:
        sys.exit(f"Cannot reach {BASE}: {error.reason}. Is 'docker compose up' running?")


def register(email, full_name, role):
    call("POST", "/auth/register",
         {"email": email, "password": PASSWORD, "fullName": full_name, "role": role})


def login(email, password=PASSWORD):
    return call("POST", "/auth/login", {"email": email, "password": password})["accessToken"]


def main():
    admin = login(ADMIN_EMAIL, ADMIN_PASSWORD)
    if call("GET", "/animals", token=admin):
        sys.exit("The database is not empty. Run 'docker compose down -v', start the stack and try again.")

    # Approved shelter (K2): it can list animals and decide applications.
    register("owner@demo.com", "Deniz Kaya", "SHELTER_OWNER")
    owner = login("owner@demo.com")
    shelter = call("POST", "/shelters", {
        "name": "Patiler Barinagi", "address": "Cankaya, Ankara",
        "contactEmail": "owner@demo.com", "phone": "0312 555 10 10",
        "description": "A small shelter for dogs and cats.",
        "operatingHours": "09:00-17:00"}, owner)
    call("POST", f"/admin/shelters/{shelter['id']}/approve", token=admin)

    def animal(name, species, breed, age, gender, description):
        return call("POST", "/animals", {
            "name": name, "species": species, "breed": breed, "ageYears": age,
            "gender": gender, "description": description, "imageUrls": [IMAGE]}, owner)

    pamuk = animal("Pamuk", "Dog", "Golden Retriever", 2, "Female", "Friendly and vaccinated.")
    boncuk = animal("Boncuk", "Cat", "Tekir", 3, "Male", "Calm and house-trained.")
    karamel = animal("Karamel", "Dog", "Mixed", 4, "Male", "Loves long walks.")
    animal("Tarcin", "Cat", "Van", 1, "Female", "Playful kitten.")

    # Adopter accounts. Adopter 1 and Adopter 2 apply for Pamuk live.
    register("adopter1@demo.com", "Ayse Yilmaz", "ADOPTER")
    register("adopter2@demo.com", "Mehmet Demir", "ADOPTER")
    register("adopter3@demo.com", "Can Arslan", "ADOPTER")
    adopter2 = login("adopter2@demo.com")
    adopter3 = login("adopter3@demo.com")

    # Ban step (BR-07): Adopter 2 has a Pending application for Boncuk.
    call("POST", "/applications", {
        "animalId": boncuk["id"], "livesInApartment": False, "documents": [],
        "note": "We have a garden."}, adopter2)

    # Cancel step (K35): Karamel is Reserved for Adopter 3 (approved, no handover yet).
    karamel_application = call("POST", "/applications", {
        "animalId": karamel["id"], "livesInApartment": True,
        "documents": [{"type": "APARTMENT_PERMISSION", "url": PERMISSION}],
        "note": "Our building allows dogs."}, adopter3)
    call("POST", f"/applications/{karamel_application['id']}/approve", token=owner)

    # Shelter registration for the Admin to approve live (FR-04, Screens 17-18).
    register("newowner@demo.com", "Mert Aksoy", "SHELTER_OWNER")
    call("POST", "/shelters", {
        "name": "Mavi Pati Barinagi", "address": "Kecioren, Ankara",
        "contactEmail": "info@mavipati.example.com", "phone": "0312 444 20 20"},
        login("newowner@demo.com"))

    print(f"""
Demo data ready. Password for every demo account: {PASSWORD}
Admin: {ADMIN_EMAIL} (password from .env)

Shelter Owner  owner@demo.com      Patiler Barinagi (Approved)
Adopter 1      adopter1@demo.com   applies for Pamuk live (apartment: first without, then with the permission link)
Adopter 2      adopter2@demo.com   applies for Pamuk live; has a Pending application for Boncuk (ban step)
Adopter 3      adopter3@demo.com   Karamel is Reserved for this adopter (cancel reservation step)
New owner      newowner@demo.com   Mavi Pati Barinagi is waiting for Admin approval

Animals: Pamuk (Dog, Available, id {pamuk['id']}), Boncuk (Cat, Available, Pending application),
         Karamel (Dog, Reserved, id {karamel['id']}), Tarcin (Cat, Available)
Apartment permission link for the BR-06 step: {PERMISSION}
""")


if __name__ == "__main__":
    main()
