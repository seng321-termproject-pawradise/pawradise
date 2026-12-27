# Pawradise – Docker Compose Deployment Plan

**Course:** SENG 321 – Software Engineering  
**Sprint:** Sprint 2 (plan), updated in Sprint 4 (container hardening, recovery and backup)  
**Responsible Role:** DevOps Engineer  
**Status:** Implemented in `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile` and `frontend/nginx.conf`

## 1. Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Frontend | React + Nginx | Web interface and reverse proxy |
| Backend | FastAPI (Python) | REST API and business logic |
| Database | MySQL | Persistent relational data |
| Orchestration | Docker Compose | Multi-container deployment |

## 2. Deployment Architecture

The application will consist of three Docker Compose services:

- `frontend`: Serves the React production build using Nginx.
- `backend`: Runs the FastAPI application.
- `db`: Runs MySQL with persistent storage.

Request flow:

Browser → Nginx (Port 80) → `/api/` → FastAPI (Port 8000) → MySQL (Port 3306)

## 3. Network and Port Configuration

- Only port `80` will be publicly exposed through Nginx. Inside the container Nginx listens on `8080`, because the image runs without root (Section 9); Docker Compose publishes it as port `80` on the host.
- FastAPI will communicate through the internal Docker network.
- MySQL port `3306` will not be publicly exposed.
- During local development, FastAPI port `8000` may optionally be bound to `127.0.0.1` for Swagger UI access.
- Nginx will forward `/api/` requests to FastAPI.
- The frontend and API will share the same origin, avoiding the need for cross-origin requests.

## 4. Environment Variables and Security

Sensitive configuration will be stored in a local `.env` file and excluded from Git.

A `.env.example` file will document required configuration variables using placeholder values.

Required variables include:

- `MYSQL_DATABASE`
- `MYSQL_USER`
- `MYSQL_PASSWORD`
- `MYSQL_ROOT_PASSWORD`
- `DATABASE_URL`
- `JWT_SECRET`
- `JWT_ALGORITHM=HS256`
- `ACCESS_TOKEN_EXPIRE_MINUTES=30`
- `ADMIN_EMAIL` and `ADMIN_PASSWORD` (first admin account, created by the seed step; see Section 6)

JWT access tokens will expire after 30 minutes. Refresh tokens are not planned for the initial version. Expired or invalid tokens will result in `401 Unauthorized`, requiring the user to log in again.

No real credentials or secret values will be committed to the repository.

## 5. Data Persistence

MySQL data will be stored in a Docker named volume called `mysql_data`.

The volume will preserve database data when containers are stopped, removed, or recreated, unless the volume is explicitly deleted.

## 6. Startup and Initialization

- **Single command:** The whole system starts with `docker compose up --build` (NFR-10).
- **Start order:** `depends_on` with health checks starts `db` first, then `backend`, and `frontend` (Nginx) last.
- **Admin accounts:** Admin users are created by a seed step during deployment, not through public registration (A-03).

## 7. Deployment Responsibilities

The DevOps Engineer is responsible for documenting the deployment architecture, Docker Compose service structure, network exposure, environment configuration, and persistent storage strategy.

The Dockerfiles, the Compose configuration and the Nginx configuration were implemented in Sprint 3 (#74) and hardened in Sprint 4 (Section 9).

## 8. Architecture Alignment

This plan follows the team's approved React + FastAPI + MySQL architecture and supports the deployment and security requirements documented in `docs/06-architecture.md` and `docs/08-nfr.md`.

## 9. Container Security

Findings of the SonarQube Cloud analysis that were fixed in Sprint 4:

| Measure | Where | Why |
|---|---|---|
| The backend runs as the unprivileged user `appuser` (UID 10001) | `backend/Dockerfile` | A compromised process does not run as root in the container. |
| Nginx uses the `nginxinc/nginx-unprivileged` image, runs as user `nginx` and listens on `8080` | `frontend/Dockerfile`, `frontend/nginx.conf` | Same reason; ports below 1024 would need root. |
| The backend image contains only `app/`, `alembic/` and `alembic.ini` | `backend/Dockerfile` | No tests, local databases or `.env` files can end up in the image. |
| `pip install --only-binary :all:` and `npm ci --ignore-scripts` | both Dockerfiles | No package installation script runs during the build. Direct dependencies are pinned. |

## 10. Recovery and Backup

The commands below work the same in PowerShell and in Bash. Run them from the repository root while the system is running.

### 10.1 A container crashes

Every service has `restart: unless-stopped`, so Docker starts a container again when its process ends, and the health checks report when it is ready again.

| Demo | Command | Measured result (19 December 2026) |
|---|---|---|
| Backend process ends | `docker compose exec backend sh -c 'kill 1'` | Running again after about 3 seconds; one request in between got `502`, then `/api/health` answered normally. |
| MySQL process ends | `docker compose exec db sh -c 'kill 1'` | Running and healthy again after about 5 seconds; the backend reconnected by itself and `/api/health` kept answering. |

Check with `docker compose ps`: the service shows `Up … (healthy)` again, and `docker inspect -f '{{.RestartCount}}' pawradise-backend-1` counts the restarts.

`docker compose stop`, `docker stop` and `docker kill` count as a manual stop: `unless-stopped` deliberately does not restart such a container. Start it again with `docker compose start <service>`.

### 10.2 Data survives a restart

MySQL stores its data in the named volume `mysql_data` (Section 5).

| Command | Data |
|---|---|
| `docker compose down`, then `docker compose up -d` | Kept. Tested: a user registered before `down` still exists after `up` (registering the same email again returns `409`). |
| `docker compose down -v` | **Deleted**: `-v` removes the volume. Make a backup first (Section 10.3). |

### 10.3 Back up and restore the database

Backup: write a dump inside the `db` container, then copy it to `backups/` on the host.

```sh
docker compose exec db sh -c 'MYSQL_PWD=$MYSQL_ROOT_PASSWORD mysqldump -u root --single-transaction --routines --triggers $MYSQL_DATABASE > /tmp/pawradise-backup.sql'
docker compose cp db:/tmp/pawradise-backup.sql ./backups/pawradise-backup.sql
```

Restore: copy the dump into the container and load it. This replaces the tables of the database with the state of the backup.

```sh
docker compose cp ./backups/pawradise-backup.sql db:/tmp/pawradise-restore.sql
docker compose exec db sh -c 'MYSQL_PWD=$MYSQL_ROOT_PASSWORD mysql -u root $MYSQL_DATABASE < /tmp/pawradise-restore.sql'
```

The variables are read inside the container, from the values Docker Compose took from `.env`, so no password is typed on the command line. `backups/` is ignored by Git: a dump contains user data and password hashes.

Tested on 19 December 2026: after a backup a new user was registered; after the restore that user no longer existed and the users from before the backup were still there.

### 10.4 Demo scenario

1. `docker compose up --build -d`, then `docker compose ps`: all three services are `healthy`.
2. Register a user in the web application and make a backup (Section 10.3).
3. End the backend process (Section 10.1) and show that it comes back and the application keeps working.
4. `docker compose down` and `docker compose up -d`: the user still exists.
5. Register a second user, restore the backup and show that only the first user exists.
