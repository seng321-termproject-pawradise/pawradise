"""NFR-10. Run three disposable Compose deployments."""

import json
import os
import platform
import secrets
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def deploy(attempt):
    project = "paw-smoke-" + secrets.token_hex(8)
    env = dict(os.environ, ADMIN_EMAIL="admin@example.com", MYSQL_DATABASE="paw",
               MYSQL_USER="paw", JWT_ALGORITHM="HS256", ACCESS_TOKEN_EXPIRE_MINUTES="30")
    for key in ("ADMIN_PASSWORD", "MYSQL_PASSWORD", "MYSQL_ROOT_PASSWORD", "JWT_SECRET"):
        env[key] = secrets.token_hex(20)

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
        base = "http://" + compose("port", "frontend", "80", capture=True).strip()
        with urlopen(base, timeout=15) as response:
            if b'id="root"' not in response.read():
                raise RuntimeError("Missing React root")
        with urlopen(base + "/api/health", timeout=15) as response:
            if json.load(response).get("status") != "ok":
                raise RuntimeError("Unhealthy API")
        credentials = {"email": env["ADMIN_EMAIL"], "password": env["ADMIN_PASSWORD"]}
        login = Request(base + "/api/auth/login", json.dumps(credentials).encode(),
                        {"Content-Type": "application/json"})
        with urlopen(login, timeout=15) as response:
            session = json.load(response)
        if session["user"]["role"] != "ADMIN":
            raise RuntimeError("Incorrect seeded role")
        listing = Request(base + "/api/animals",
                          headers={"Authorization": "Bearer " + session["accessToken"]})
        with urlopen(listing, timeout=15) as response:
            if json.load(response) != []:
                raise RuntimeError("Expected an empty listing on first startup")
        print(f"PASS {attempt}: SPA, API health, admin login, empty animal list", flush=True)
    finally:
        compose("down", "--volumes", "--rmi", "local")


if __name__ == "__main__":
    print(platform.platform(), flush=True)
    subprocess.run(["docker", "compose", "version"], check=True)
    for number in range(1, 4):
        deploy(number)
