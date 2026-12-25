"""NFR-04 usability test: prepare the synthetic data for one participant.

Run on a disposable test stack before each participant. `docker compose down -v`
deletes the mysql_data volume and all its data, so never use it on a stack to keep:
    docker compose down -v
    docker compose up --build -d --wait
    python qa/usability_setup.py

It uses only the public API (no database access) and prints the moderator card.
It signs in as the Admin with ADMIN_EMAIL / ADMIN_PASSWORD from the environment;
set them to the values Docker Compose reads from .env (see qa/README.md).
"""

import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("PAWRADISE_URL", "http://localhost").rstrip("/") + "/api"
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@pawradise.com")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin12345")
PASSWORD = "Usability123"
IMAGE = "https://placehold.co/600x400.png"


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


def register(email, full_name, role):
    call("POST", "/auth/register",
         {"email": email, "password": PASSWORD, "fullName": full_name, "role": role})


def login(email, password=PASSWORD):
    return call("POST", "/auth/login", {"email": email, "password": password})["accessToken"]


def main():
    admin = login(ADMIN_EMAIL, ADMIN_PASSWORD)
    if call("GET", "/animals", token=admin):
        sys.exit("The database is not empty. Run 'docker compose down -v' and start again.")

    # Approved shelter with two cats: Luna (task B) and Tarcin (task C)
    register("owner@example.com", "Deniz Kaya", "SHELTER_OWNER")
    owner = login("owner@example.com")
    shelter = call("POST", "/shelters", {
        "name": "Patiler Barinagi", "address": "Cankaya, Ankara",
        "contactEmail": "owner@example.com", "phone": "0312 555 10 10",
        "operatingHours": "09:00-17:00"}, owner)
    call("POST", f"/admin/shelters/{shelter['id']}/approve", token=admin)

    def cat(name, age):
        return call("POST", "/animals", {
            "name": name, "species": "Cat", "breed": "Tekir", "ageYears": age,
            "gender": "Female", "description": "Friendly and calm.",
            "imageUrls": [IMAGE]}, owner)

    luna = cat("Luna", 2)
    tarcin = cat("Tarcin", 3)

    # Eligible Pending application for Tarcin (house, cat: no documents needed)
    register("applicant@example.com", "Ali Demir", "ADOPTER")
    applicant = login("applicant@example.com")
    call("POST", "/applications", {
        "animalId": tarcin["id"], "livesInApartment": False, "documents": [],
        "note": "We have a garden."}, applicant)

    # Accounts the moderator signs in before tasks B and D
    register("adopter@example.com", "Ece Yilmaz", "ADOPTER")
    register("newowner@example.com", "Mert Aksoy", "SHELTER_OWNER")

    print(f"""
Ready. Password for every account: {PASSWORD}

Task A  Logged out. Give the participant: email newuser@example.com, password {PASSWORD}
Task B  Sign in as adopter@example.com, open /animals.            Luna (id {luna['id']})
Task C  Sign in as owner@example.com, open /shelter/applications. Tarcin (id {tarcin['id']})
Task D  Sign in as newowner@example.com, open /shelter/profile.
        Details card: Mavi Pati Barinagi | Kecioren, Ankara | info@mavipati.example.com | 0312 444 20 20
""")


if __name__ == "__main__":
    main()
