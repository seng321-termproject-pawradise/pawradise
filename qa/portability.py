"""NFR-10. Run three disposable Compose deployments."""

import json
import os
import platform
import secrets
import subprocess
from http.client import HTTPConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_cancellation(fetch, admin):
    """Exercise K35 on the first disposable MySQL stack through Nginx."""
    def api(path, auth, data=None, expected=200):
        headers = {"Content-Type": "application/json", **auth}
        body = None if data is None else json.dumps(data)
        return json.loads(fetch("/api" + path, body, headers, expected))

    def register(name, role):
        credentials = {"email": name + "@example.com", "password": secrets.token_hex(16)}
        api("/auth/register", {}, dict(credentials, fullName=name, role=role), 201)
        login = api("/auth/login", {}, credentials)
        return {"Authorization": "Bearer " + login["accessToken"]}, login["user"]["id"]

    owner, owner_id = register("owner", "SHELTER_OWNER")
    adopter, _ = register("adopter", "ADOPTER")
    other, _ = register("other", "ADOPTER")
    shelter = api("/shelters", owner, {
        "name": "QA Rescue", "address": "12 Park Street", "phone": "05551234567",
        "contactEmail": "owner@example.com",
    }, 201)
    api(f"/admin/shelters/{shelter['id']}/approve", admin, {})
    dog = api("/animals", owner, {
        "name": "Luna", "species": "Dog", "ageYears": 2,
        "imageUrls": ["https://example.com/dog.jpg"],
    }, 201)
    animal = f"/animals/{dog['id']}"
    form = {"animalId": dog["id"], "livesInApartment": False, "documents": []}
    first = api("/applications", adopter, form, 201)
    second = api("/applications", other, form, 201)
    application = f"/applications/{first['id']}"
    competing = f"/applications/{second['id']}"
    api(application + "/approve", owner, {})
    before = api(competing, other)
    if before["status"] != "Rejected" or api(animal, owner)["status"] != "Reserved":
        raise RuntimeError("Expected a reservation and an auto-rejected competitor")

    result = api(animal + "/cancel-reservation", owner, {})
    for record in (result, api(animal, owner)):
        if record["status"] != "Available" or record["ownerAdopterId"] is not None:
            raise RuntimeError("Cancellation did not release the animal")
    after = api(application, adopter)
    if after["status"] != "Rejected" or api(competing, other) != before:
        raise RuntimeError("Incorrect application state after cancellation")

    def verify_change(history, previous, current):
        matches = [item for item in history if item["previousStatus"] == previous
                   and item["newStatus"] == current and item["changedBy"] == owner_id]
        if len(matches) != 1:
            raise RuntimeError(f"Expected one owner history entry for {previous} -> {current}")

    verify_change(after["statusHistory"], "Approved", "Rejected")
    verify_change(api(animal + "/status-history", owner), "Reserved", "Available")
    if api("/applications", other, form, 201)["status"] != "Pending":
        raise RuntimeError("Reapplication did not start pending")
    print("PASS K35: reservation released, both histories, competitor unchanged, reapplication", flush=True)


def deploy(attempt):
    project = "paw-smoke-" + secrets.token_hex(8)
    env = dict(os.environ, ADMIN_EMAIL="admin@example.com", MYSQL_DATABASE="paw",
               MYSQL_USER="paw", JWT_ALGORITHM="HS256", ACCESS_TOKEN_EXPIRE_MINUTES="30")
    for key in ("ADMIN_PASSWORD", "MYSQL_PASSWORD", "MYSQL_ROOT_PASSWORD", "JWT_SECRET"):
        env[key] = secrets.token_hex(20)

    # Read the container target before replacing the host binding. Non-root
    # Nginx listens on 8080 (#175), while older checkouts still use 80.
    config = subprocess.run(
        ["docker", "compose", "-f", "docker-compose.yml", "config", "--format", "json", "frontend"],
        cwd=ROOT, env=env, check=True, text=True, capture_output=True,
    )
    binding, = json.loads(config.stdout)["services"]["frontend"]["ports"]
    target = str(binding["target"])
    env["QA_FRONTEND_PORT"] = target

    def compose(*args, capture=False):
        return subprocess.run(
            ["docker", "compose", "-p", project, "-f", "docker-compose.yml",
             "-f", "qa/ports.yaml", *args],
            cwd=ROOT, env=env, check=True, text=True, capture_output=capture
        ).stdout

    print(f"Attempt {attempt}: {project}", flush=True)
    try:
        compose("up", "--build", "-d", "--wait", "--wait-timeout", "240")
        compose("ps")
        # Only connect to the published loopback socket. Do not follow redirects
        # or forward the synthetic login and bearer token through HTTP proxies.
        host, port = compose("port", "frontend", target, capture=True).strip().rsplit(":", 1)
        if host != "127.0.0.1" or not 1 <= int(port) <= 65535:
            raise RuntimeError("Expected a loopback-only frontend port")

        def fetch(path, data=None, headers=None, expected=200):
            connection = HTTPConnection("127.0.0.1", int(port), timeout=15)
            try:
                connection.request("POST" if data else "GET", path, data, headers or {})
                response = connection.getresponse()
                if response.status != expected:
                    raise RuntimeError(f"{path} returned {response.status}")
                return response.read()
            finally:
                connection.close()

        if b'id="root"' not in fetch("/"):
            raise RuntimeError("Missing React root")
        if json.loads(fetch("/api/health")).get("status") != "ok":
            raise RuntimeError("Unhealthy API")
        credentials = {"email": env["ADMIN_EMAIL"], "password": env["ADMIN_PASSWORD"]}
        session = json.loads(fetch("/api/auth/login", json.dumps(credentials),
                                   {"Content-Type": "application/json"}))
        if session["user"]["role"] != "ADMIN":
            raise RuntimeError("Incorrect seeded role")
        auth = {"Authorization": "Bearer " + session["accessToken"]}
        if json.loads(fetch("/api/animals", headers=auth)) != []:
            raise RuntimeError("Expected an empty listing on first startup")
        print(f"PASS {attempt}: SPA, API health, admin login, empty animal list", flush=True)
        if attempt == 1:
            check_cancellation(fetch, auth)
    finally:
        compose("down", "--volumes", "--rmi", "local")


if __name__ == "__main__":
    print(platform.platform(), flush=True)
    subprocess.run(["docker", "compose", "version"], check=True)
    for number in range(1, 4):
        deploy(number)
