"""NFR-10. Run three disposable Compose deployments."""

import json
import os
import platform
import secrets
import subprocess
from http.client import HTTPConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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

        def fetch(path, data=None, headers=None):
            connection = HTTPConnection("127.0.0.1", int(port), timeout=15)
            try:
                connection.request("POST" if data else "GET", path, data, headers or {})
                response = connection.getresponse()
                if response.status != 200:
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
    finally:
        compose("down", "--volumes", "--rmi", "local")


if __name__ == "__main__":
    print(platform.platform(), flush=True)
    subprocess.run(["docker", "compose", "version"], check=True)
    for number in range(1, 4):
        deploy(number)
