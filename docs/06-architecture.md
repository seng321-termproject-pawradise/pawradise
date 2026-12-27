# Pawradise – Architecture Document (C4 Model and UML)

| Item | Value |
|---|---|
| Document | `docs/06-architecture.md` |
| Version | 2.2 |
| Status | Final (Sprint 4) – aligned with the implemented code |
| Owner | Işıl Gültekin (Software Architect) |
| Related issues | #53 (baseline), #163 (alignment with the code), #193 (cancel reservation, K35) |
| Related documents | `docs/02-vision-boundary.md`, `api/openapi.yaml`, `docs/07-srs.md`, `docs/08-nfr.md`, `docs/09-ui-ux.md` |

---

## 1. Introduction

### 1.1 Purpose

This document describes the software architecture of Pawradise – Animal Shelter & Adoption System. It records the main architectural decisions, shows the system structure with the C4 model, and describes the domain, data, behaviour and deployment views with UML diagrams.

### 1.2 Scope

The document describes the architecture as implemented in the final release (Sprint 4). It started as the Sprint 2 baseline and was aligned with the code in Sprint 4 (#163): every component in Section 5 maps to a file in `backend/app` or `frontend/src`. It is consistent with the OpenAPI contract, the functional requirements (FR-01 – FR-21), the non-functional requirements (official NFR-01 – NFR-09, and NFR-10, a team-defined deployment requirement in `docs/08-nfr.md`) and the team decisions K1 – K36 (`docs/meetings/`).

Decisions after the baseline that shape the architecture:

| Decision | Topic | Where in this document |
|---|---|---|
| K20, K21 | Common lock order and locking reads after locking | ADR-04, Sections 5.2, 8.2, 8.3 |
| K22 | Animal listing by role | ADR-05, Section 5.1 |
| K23 | One Pending application per adopter and animal | Section 9.2 |
| K24 | Merge order and code freeze for the final release | Process decision; not an architectural constraint |
| K25 | Admin access to Screen 9 (archive) and Screen 14 (history) | Sections 5.3, 9.1 |
| K26 – K28 | SonarQube Cloud, Playwright end-to-end tests and MySQL tests in CI | Section 11.4 |
| K29 | This document is aligned with the final code | Whole document |
| K30 | Recovery after a container failure, data persistence, backup and restore | ADR-06, Section 10.2 |
| K31 – K34 | Traceability, freeze dates, repository rules, Scrum records | Process decisions; not architectural constraints |
| K35 | Cancel the reservation when the handover does not happen (closes OI-01) | Sections 5.1, 5.2, 9.1, 9.2, 11.1, 12 |
| K36 | OI-05, OI-06 and OI-07 closed by confirming the implemented behaviour | No architectural change; see Sections 6.2 and 9.1 |

### 1.3 Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React (served by Nginx) |
| Backend | Python, FastAPI, SQLAlchemy |
| Database | MySQL (InnoDB) |
| Authentication | JWT access tokens, bcrypt password hashing |
| Deployment | Docker Compose (3 containers) |

---

## 2. Architecture Decisions (ADRs)

Each decision records its context, the decision, the alternatives considered and the consequences. All decisions below are accepted by the team (decisions K1, K8, K9).

| ADR | Decision | Related requirements |
|---|---|---|
| ADR-01 | Modular monolith | NFR-08, NFR-10 |
| ADR-02 | Layered backend (Router → Service → Repository) | BR-01 – BR-09 |
| ADR-03 | API-first REST design with OpenAPI | NFR-05 |
| ADR-04 | MySQL InnoDB with pessimistic row locking for approvals | NFR-08, BR-02, BR-08 |
| ADR-05 | JWT authentication and bcrypt password hashing | NFR-02, NFR-03, BR-07 |
| ADR-06 | Docker Compose deployment with Nginx as the single entry point | NFR-10 |
| ADR-07 | Separate status history tables | NFR-09, BR-09 |

### ADR-01: Modular Monolith

**Context.** The system has four functional areas (identity, shelters, animals, adoption applications) that share one data set. The most important operations, such as approving an application or banning an adopter, change data from several areas in a single atomic step (BR-02, BR-07). The team has six members and a ten-week schedule.

**Decision.** The backend is built as one deployable FastAPI application, divided into modules: `auth`, `users` (including admin operations), `shelters`, `animals`, `applications` and `history`. Modules communicate through service-layer function calls, not over the network.

**Alternatives considered.** Microservices (one service per area) were rejected: atomic operations across areas would need distributed transactions, and the operational cost (more containers, network calls, separate databases) is not justified for this team size and scope.

**Consequences.** A single database transaction can cover animals, applications and history. There is one backend container to build and deploy. Module boundaries are kept by package structure and code review, so they are not enforced at runtime.

### ADR-02: Layered Backend (Router → Service → Repository)

**Context.** Business rules (BR-01 – BR-09) must be applied the same way regardless of which endpoint triggers them, and the backend must be testable (unit-test coverage target in Sprint 3).

**Decision.** Each module has three layers:

| Layer | Responsibility | Must not |
|---|---|---|
| Router | HTTP endpoints, request/response validation (Pydantic schemas), authentication and role dependencies, mapping errors to HTTP status codes | Contain business rules or SQL |
| Service | Business rules, eligibility checks, status transitions, transaction boundaries, writing status history | Know about HTTP |
| Repository | Database access with SQLAlchemy (queries, locking reads, inserts, updates) | Contain business rules |

Dependencies point downwards only: Router → Service → Repository.

**Alternatives considered.** Putting logic directly in route handlers was rejected because the same rules (for example, BR-07 auto-rejection) would be duplicated and hard to test.

**Consequences.** Services can be unit-tested without HTTP, and repositories can be replaced with test doubles. Some simple operations pass through layers that add little logic; this is accepted for consistency.

### ADR-03: API-First REST Design with OpenAPI

**Context.** Frontend, backend and UI design are developed in parallel by different team members.

**Decision.** The REST contract in `api/openapi.yaml` is the single source of truth for endpoints, request and response schemas, status codes and the common error body `{status, error, message}`. The contract is changed through pull requests before the implementation changes. Figma screens are mapped to `operationId`s.

**Alternatives considered.** Generating the contract from backend code only was rejected, because frontend and design work would have to wait for the backend.

**Consequences.** Teams can work in parallel against a stable contract. FastAPI also generates its own OpenAPI document at runtime; it must be compared with `api/openapi.yaml` to detect drift between contract and code.

### ADR-04: MySQL InnoDB with Pessimistic Row Locking for Approvals

**Context.** Two shelter-owner requests may try to approve applications at the same time. The system must guarantee that only one application is approved per animal (BR-02, NFR-08) and that an adopter never exceeds three Reserved or Adopted animals (BR-08), even when approvals for different animals of the same adopter run concurrently.

**Decision.** MySQL with the InnoDB engine (transactions, row-level locks, foreign keys) is used. The approval transaction:

1. Locks the `users` rows of the applicant and of every adopter with a Pending application for the same animal, in ascending ID order, with `SELECT … FOR UPDATE`.
2. Locks the animal row with `SELECT … FOR UPDATE`.
3. Locks the application row with `SELECT … FOR UPDATE`.
4. Re-checks the application status, the animal status, the required documents and the BR-08 count **after** the locks are acquired. Every re-check uses a locking read (`FOR UPDATE` or `FOR SHARE`).
5. Updates the application and the animal, auto-rejects competing Pending applications (locked in ascending ID order) and writes the status history.
6. Commits.

All state-changing operations take locks in the same order, **users → animals → applications** (decision K20), to avoid deadlocks. A request that finds the application no longer Pending or the animal no longer Available returns 409; a request that finds a required document missing or the limit reached returns 422.

Two details were found by the MySQL concurrency tests (#99) and are part of the decision:

- *Foreign-key locks (K20).* When an application's status changes, InnoDB checks the `adopter_id` foreign key and takes a shared lock on that adopter's `users` row. The approval rejects the other Pending applications of the animal, so it touches the rows of several adopters. If these adopters were locked only implicitly, after the animal, two concurrent approvals for the same animal deadlocked. The approval therefore locks all of these adopters explicitly, before the animal. Every other operation that changes an application's status (reject, withdraw, ban) also locks the adopter first.
- *Locking reads after locking (K21).* MySQL's default isolation level is REPEATABLE READ: a plain `SELECT` inside a transaction can return the snapshot taken before the request waited for its locks. The BR-08 count therefore uses `SELECT … FOR SHARE`, which always reads the latest committed rows. With a plain `SELECT`, two concurrent approvals for the same adopter could both pass the limit check.

**Alternatives considered.**
- *Optimistic locking* (version column, retry on conflict): rejected because the adopter-limit check involves several rows and would need more complex retry logic.
- *SERIALIZABLE isolation for all transactions*: rejected because it increases lock contention and deadlocks for ordinary read operations.

**Consequences.** Concurrent approvals for the same animal or the same adopter are serialized; others run in parallel. An approval also waits for any concurrent operation on one of the competing adopters (for example a ban), which is acceptable because these operations are short. The behaviour is verified by the MySQL concurrency tests of NFR-08 (`backend/tests/test_approval_quota_mysql.py`): concurrent approvals for the same animal (exactly one 200, the others 409, no deadlock) and for the same adopter at the BR-08 limit (exactly one 200, the other 422). The unit tests use SQLite, which does not support row locks, so these tests run against MySQL.

### ADR-05: JWT Authentication and bcrypt Password Hashing

**Context.** All operations except registration and login require an authenticated user with a role (NFR-03). Passwords must never be stored in plain text (NFR-02).

**Decision.**
- Passwords are hashed with bcrypt (work factor 12). Only the hash is stored; it is never returned by the API.
- Login returns a signed JWT access token (HS256, secret `JWT_SECRET` from the environment) with a lifetime of **30 minutes**. There is no refresh token: after expiry the API returns 401 and the user logs in again (decision K9).
- On every protected request the backend verifies the token and loads the user from the database, so that the current role, the ban flag (BR-07) and, for shelter owners, the shelter registration status (decision K2) are always up to date.
- Logout is handled by the client discarding the token.
- Authorization depends on the data as well as the role. `GET /animals` returns different animals per role (decision K22): an Adopter sees only Available animals (asking for another status returns 403), a Shelter Owner sees all animals of their own Approved shelter, and an Admin sees all animals. Shelter Owners can act only on the animals and applications of their own shelter (403 otherwise).

**Alternatives considered.**
- *Server-side sessions*: rejected; a stateless token keeps the backend simpler and fits the API-first design.
- *Refresh tokens*: rejected for the first release to keep the design simple (K9).

**Consequences.** A ban or a shelter-status change takes effect on the next request, not at token expiry. Because tokens are not stored on the server, a token copied before logout remains valid until it expires; the short 30-minute lifetime limits this risk.

### ADR-06: Docker Compose Deployment with Nginx as the Single Entry Point

**Context.** The system must start with a single command on the team's machines and in the final demo (NFR-10).

**Decision.** Three containers are defined in one Docker Compose project (decision K8):

| Container | Content | Port |
|---|---|---|
| `frontend` | Nginx serving the React build; forwards `/api/` requests to the backend | 8080 in the container, published as port 80 on the host: the only port reachable from other machines |
| `backend` | FastAPI on Uvicorn | 8000 on the internal network; also bound to `127.0.0.1:8000` on the host for Swagger UI, so it is not reachable from other machines |
| `db` | MySQL with the named volume `mysql_data` | 3306, internal network only |

Secrets are read from a `.env` file that is not committed; the repository contains only `.env.example`.

**Alternatives considered.** Publishing the backend port directly to the browser was rejected: it would require CORS configuration and expose the backend.

**Consequences.** Browser and API share one origin, so no CORS is needed. The database and backend are not reachable from other machines. Health checks make the services start in the right order (db → backend → frontend), and the restart policy `unless-stopped` restarts a container that stops unexpectedly; the data stays in the `mysql_data` volume (Section 10.2). Both application containers run without root, so a compromised process has no administrator rights in its container.

### ADR-07: Separate Status History Tables

**Context.** Every animal and application status change must be recorded immutably (BR-09, NFR-09). The API returns these records through one schema, `StatusChange` (`entityType`, `entityId`).

**Decision.** Animal and application status changes are stored in two tables, `animal_status_history` and `application_status_history`, each with a foreign key to its animal or application.

**Alternatives considered.** A single polymorphic table (`entityType` + `entityId`) was rejected: `entityId` could refer to either an animal or an application, so the database could not enforce a foreign key.

**Consequences.** The database guarantees that every history record refers to an existing entity. The backend maps rows from both tables to the single `StatusChange` schema. Animals and applications are never hard-deleted, so the foreign keys do not block normal operations.

---

## 3. C4 Level 1 – System Context

The context diagram shows Pawradise as a single software system, the people who use it and the external system it depends on. It is consistent with the system context in `docs/02-vision-boundary.md` (Section 6).

```mermaid
flowchart TB
    subgraph users["Users (web browser)"]
        admin["<b>Admin</b><br/>[Person]<br/>Reviews shelter registrations,<br/>moderates listings, bans users"]
        owner["<b>Shelter Owner</b><br/>[Person]<br/>Manages the shelter profile,<br/>listings, applications, handovers"]
        adopter["<b>Adopter</b><br/>[Person]<br/>Browses animals, submits and<br/>tracks adoption applications"]
    end

    pawradise["<b>Pawradise</b><br/>[Software System]<br/>Animal shelter and adoption platform<br/>connecting adopters with shelters"]

    hosting["<b>External Hosting</b><br/>[External System]<br/>Hosts animal images and adoption<br/>documents; Pawradise stores only URLs"]

    admin -- "Reviews shelters, moderates<br/>listings, manages users<br/>[Web browser]" --> pawradise
    owner -- "Manages shelter, animals<br/>and applications<br/>[Web browser]" --> pawradise
    adopter -- "Browses animals and<br/>submits applications<br/>[Web browser]" --> pawradise
    users -. "View images and open documents<br/>from stored URLs<br/>[HTTP/HTTPS URLs]" .-> hosting

    classDef person fill:#08427b,stroke:#052e56,color:#ffffff
    classDef system fill:#1168bd,stroke:#0b4884,color:#ffffff
    classDef external fill:#999999,stroke:#6b6b6b,color:#ffffff
    class admin,owner,adopter person
    class pawradise system
    class hosting external
    style users fill:#ffffff,stroke:#444444,stroke-dasharray: 5 5
```

| Element | Type | Responsibility | Related FR |
|---|---|---|---|
| Admin | Person | Reviews shelter registration requests, archives inappropriate listings, bans and unbans users. Admin accounts are seeded, not publicly registered (A-03). | FR-03 – FR-06 |
| Shelter Owner | Person | Submits and maintains the shelter profile; after approval, manages listings, reviews and decides applications, records handovers. | FR-07 – FR-12 |
| Adopter | Person | Browses and filters animals, submits, tracks and withdraws applications. | FR-13 – FR-18 |
| Pawradise | Software system | Enforces all business rules (BR-01 – BR-09) and stores all data, including the URLs of images and documents. | FR-01 – FR-21 |
| External Hosting | External system | Hosts image and document files. Pawradise never uploads, downloads or proxies these files; the user's browser opens the stored URLs directly. | FR-05, FR-08, FR-11, FR-13 – FR-16 |

**Notes.**
- Pawradise has no outgoing integrations: no payment, e-mail, messaging, maps or analytics services (out of scope).
- External Hosting is outside the system's control; an image or document link may become unavailable. The frontend shows a placeholder for broken images.

---

## 4. C4 Level 2 – Container Diagram

The container diagram zooms into Pawradise and shows the separately running parts of the system, the technologies they use and how they communicate (ADR-01, ADR-03, ADR-06).

```mermaid
flowchart TB
    user["<b>User</b><br/>[Person]<br/>Admin, Shelter Owner or Adopter"]

    subgraph boundary["Pawradise [Software System]"]
        nginx["<b>Web Server / Reverse Proxy</b><br/>[Container: Nginx]<br/>Serves the React build;<br/>forwards /api/ to the API"]
        spa["<b>Single-Page Application</b><br/>[Container: React, runs in the browser]<br/>Screens for all three roles;<br/>calls the REST API"]
        api["<b>API Application</b><br/>[Container: Python, FastAPI, Uvicorn]<br/>REST API, authentication,<br/>business rules, transactions"]
        db[("<b>Database</b><br/>[Container: MySQL, InnoDB]<br/>Users, shelters, animals,<br/>applications, status history")]
    end

    hosting["<b>External Hosting</b><br/>[External System]<br/>Hosts images and documents"]

    user -- "Opens the website<br/>[HTTP, port 80]" --> nginx
    user -- "Uses the role-specific screens<br/>[Web browser]" --> spa
    nginx -- "Delivers the React build<br/>[HTTP]" --> spa
    spa == "Sends API requests<br/>[JSON over HTTP, /api/*]" ==> nginx
    nginx -- "Forwards /api/ requests<br/>[HTTP, port 8000, internal network]" --> api
    api -- "Reads and writes<br/>[SQLAlchemy, TCP 3306]" --> db
    spa -. "Loads images and documents<br/>[HTTP/HTTPS URLs]" .-> hosting

    classDef person fill:#08427b,stroke:#052e56,color:#ffffff
    classDef container fill:#438dd5,stroke:#2e6295,color:#ffffff
    classDef external fill:#999999,stroke:#6b6b6b,color:#ffffff
    class user person
    class spa,nginx,api,db container
    class hosting external
    style boundary fill:#ffffff,stroke:#444444,stroke-dasharray: 5 5
```

| Container | Technology | Responsibility | Interfaces |
|---|---|---|---|
| Single-Page Application | React | Role-specific screens (see `docs/09-ui-ux.md`); keeps the access token for the session and sends it as `Authorization: Bearer <token>`; redirects to the login screen on 401. Contains no business rules. | Calls the REST API through `/api/*`; loads images and documents from their URLs |
| Web Server / Reverse Proxy | Nginx | Serves the static React build; forwards every `/api/` request to the API Application. The only entry point exposed to the host (port 80). | HTTP on port 80 from the browser; HTTP to the API on the internal network |
| API Application | Python, FastAPI, Uvicorn, SQLAlchemy | Implements the OpenAPI contract: authentication (JWT, bcrypt), role checks, business rules BR-01 – BR-09, transactions and row locking, status history. Internal structure: Section 5. | REST/JSON as defined in `api/openapi.yaml`; SQL to the database |
| Database | MySQL (InnoDB) | Stores all persistent data (Section 6 and Section 7); provides transactions, row-level locks and foreign keys. Data persists in the named volume `mysql_data`. | Accessible only from the API Application on the internal network |

**C4 containers and Docker containers.** In C4, a *container* is any separately running unit, so the React application running in the user's browser is a container of its own. In the deployment (Section 10) there are three Docker containers: `frontend` (Nginx with the React build), `backend` (API Application) and `db` (Database).

**HTTP and HTTPS.** The local and demo deployment serves Pawradise over HTTP on port 80, as defined in the Docker Compose plan. Serving HTTPS would require a TLS certificate on Nginx (port 443); this is out of scope for the current sprints and would not change the other containers.

**Security boundaries.** The browser is an untrusted client; every rule is enforced in the API Application. Only Nginx is reachable from outside; the API and the database are on the internal Docker network (ADR-06).

---

## 5. C4 Level 3 – Component Diagram (Backend)

The component diagram zooms into the API Application. It shows the backend modules (ADR-01) and the three layers inside them (ADR-02). Every box maps to one file in `backend/app`; the Repositories box stands for the repository modules in `backend/app/repositories`.

```mermaid
flowchart TB
    nginx["<b>Web Server / Reverse Proxy</b><br/>[Container: Nginx]"]

    subgraph api["API Application [Container: FastAPI]"]
        subgraph routers["Router layer (routers/)"]
            r_auth["<b>Auth Router</b><br/>auth.py<br/>/api/auth/*"]
            r_shelters["<b>Shelters Router</b><br/>shelters.py<br/>/api/shelters/*"]
            r_animals["<b>Animals Router</b><br/>animals.py<br/>/api/animals"]
            r_handover["<b>Handover Router</b><br/>handover.py<br/>/api/animals/{id}/handover,<br/>/api/animals/{id}/cancel-reservation"]
            r_history["<b>Status History Router</b><br/>status_history.py<br/>/api/animals/{id}/status-history"]
            r_apps["<b>Applications Router</b><br/>applications.py<br/>/api/applications/*"]
            r_admin_sh["<b>Admin Shelter Router</b><br/>admin_shelter.py<br/>/api/admin/shelters/*"]
            r_admin_us["<b>Admin User Router</b><br/>admin_user.py<br/>/api/admin/users/*"]
        end

        security["<b>Security Dependencies</b><br/>core/deps.py<br/>get_current_user, require_role,<br/>require_approved_shelter (K2)"]

        subgraph services["Service layer (services/)"]
            s_auth["<b>Auth Service</b><br/>auth_service.py<br/>Register, login, bcrypt, JWT"]
            s_shelters["<b>Shelter Service</b><br/>shelter_service.py<br/>Own shelter profile"]
            s_animals["<b>Animal Service</b><br/>animal_service.py<br/>Listings, K22 filters, archive"]
            s_handover["<b>Handover Service</b><br/>handover_service.py<br/>Reserved → Adopted;<br/>cancel: Reserved → Available"]
            s_history["<b>Status History Service</b><br/>status_history_service.py<br/>Reads animal history"]
            s_apps["<b>Application Service</b><br/>application_service.py<br/>Submit, approve, reject;<br/>locking, BR-02 – BR-08, K23"]
            s_track["<b>Application Tracking Service</b><br/>application_tracking_service.py<br/>Detail with history, withdraw"]
            s_admin_sh["<b>Admin Shelter Service</b><br/>admin_shelter_service.py<br/>Approve / reject registrations"]
            s_admin_us["<b>Admin User Service</b><br/>admin_user_service.py<br/>List, ban / unban, BR-07"]
        end

        repos["<b>Repositories</b><br/>repositories/ [SQLAlchemy]<br/>Queries, locking reads<br/>(FOR UPDATE / FOR SHARE),<br/>inserts incl. status history"]
    end

    db[("<b>Database</b><br/>[Container: MySQL]")]

    nginx -- "Forwards /api/ requests<br/>[JSON over HTTP]" --> routers
    routers -- "Use" --> security
    r_auth --> s_auth
    r_shelters --> s_shelters
    r_animals --> s_animals
    r_handover --> s_handover
    r_history --> s_history
    r_apps --> s_apps
    r_apps --> s_track
    r_admin_sh --> s_admin_sh
    r_admin_us --> s_admin_us
    services -- "Read, lock and write<br/>(one transaction per request)" --> repos
    security -- "Loads current user<br/>and shelter status" --> repos
    repos -- "SQL [TCP 3306]" --> db

    classDef container fill:#438dd5,stroke:#2e6295,color:#ffffff
    classDef component fill:#85bbf0,stroke:#5d82a8,color:#000000
    class nginx,db container
    class r_auth,r_shelters,r_animals,r_handover,r_history,r_apps,r_admin_sh,r_admin_us,security,s_auth,s_shelters,s_animals,s_handover,s_history,s_apps,s_track,s_admin_sh,s_admin_us,repos component
    style api fill:#ffffff,stroke:#444444,stroke-dasharray: 5 5
    style routers fill:#f5f5f5,stroke:#999999
    style services fill:#f5f5f5,stroke:#999999
```

### 5.1 Components

| Component | File | Layer | Responsibility | OpenAPI operations | FR |
|---|---|---|---|---|---|
| Auth Router | `routers/auth.py` | Router | Registration, login and logout endpoints | `registerUser`, `loginUser`, `logoutUser` | FR-01 |
| Shelters Router | `routers/shelters.py` | Router | Shelter profile of the current Shelter Owner | `createShelterProfile`, `getMyShelterProfile`, `updateMyShelterProfile` | FR-03, FR-07 |
| Animals Router | `routers/animals.py` | Router | Animal listing, detail, create, update and archive | `listAnimals`, `getAnimal`, `createAnimal`, `updateAnimal`, `archiveAnimal` | FR-05, FR-08, FR-09, FR-13 – FR-15 |
| Handover Router | `routers/handover.py` | Router | Physical handover and cancel reservation endpoints | `recordHandover`, `cancelReservation` | FR-12, K35 |
| Status History Router | `routers/status_history.py` | Router | Animal status history endpoint | `getAnimalStatusHistory` | FR-21 |
| Applications Router | `routers/applications.py` | Router | Application endpoints for adopters and shelter owners | `submitApplication`, `listApplications`, `getApplication`, `withdrawApplication`, `approveApplication`, `rejectApplication` | FR-10, FR-11, FR-16 – FR-20 |
| Admin Shelter Router | `routers/admin_shelter.py` | Router | Shelter registration review (Admin only) | `listShelterRegistrationRequests`, `approveShelterRegistration`, `rejectShelterRegistration` | FR-03, FR-04 |
| Admin User Router | `routers/admin_user.py` | Router | User management (Admin only) | `listUsers`, `banUser`, `unbanUser` | FR-06 |
| Security Dependencies | `core/deps.py` | Cross-cutting | `get_current_user` verifies the JWT and loads the user (rejects banned users, BR-07); `require_role` checks the role; `require_approved_shelter` requires an Approved shelter profile (K2). Returns 401 or 403. | All protected operations | FR-02, NFR-03 |
| Auth Service | `services/auth_service.py` | Service | Creates users with bcrypt password hashes, verifies credentials, issues 30-minute JWT access tokens | – | FR-01, NFR-02 |
| Shelter Service | `services/shelter_service.py` | Service | Creates and updates the Shelter Owner's own profile (one profile per owner, 409 on a second) | – | FR-03, FR-07 |
| Animal Service | `services/animal_service.py` | Service | Creates and updates listings; lists animals with the role rules of K22; archives listings (owner or Admin, K25) | – | FR-05, FR-08, FR-09, FR-13 – FR-15 |
| Handover Service | `services/handover_service.py` | Service | Records handover: locks the approved adopter, then the animal (K20); Reserved → Adopted; sets `ownerAdopterId`. Cancels a reservation (K35): locks the approved adopter, the animal, then the application (K20); Reserved → Available and Approved → Rejected | – | FR-12, K35 |
| Status History Service | `services/status_history_service.py` | Service | Reads the animal status history for the owning shelter or an Admin; maps rows to `StatusChange` (ADR-07) | – | FR-21 |
| Application Service | `services/application_service.py` | Service | Submits applications (BR-06, K23); approves with row locking (ADR-04), document and BR-08 checks and auto-rejection of competing applications (BR-02); rejects applications | – | FR-10, FR-11, FR-16, FR-19, FR-20 |
| Application Tracking Service | `services/application_tracking_service.py` | Service | Returns an application with its documents and status history to its adopter or owning shelter; withdraws Pending applications (BR-03) | – | FR-17, FR-18, FR-21 |
| Admin Shelter Service | `services/admin_shelter_service.py` | Service | Lists Pending shelter registrations; approves or rejects them | – | FR-03, FR-04 |
| Admin User Service | `services/admin_user_service.py` | Service | Lists users; bans and unbans users; on ban, locks the adopter and rejects all Pending applications in the same transaction (BR-07) | – | FR-06 |
| Repositories | `repositories/*.py` | Repository | SQLAlchemy queries for all entities, including locking reads (`FOR UPDATE`, `FOR SHARE`) and inserts into both status history tables (`history_repository`) | – | – |

### 5.2 Rules Between Components

- Routers call only services and security dependencies; they never access repositories directly.
- Services own the transaction boundary. A service that changes a status inserts the history record through the repositories inside the same transaction, so a status change and its history record are committed together (BR-09). The Status History Service only reads.
- Every service that changes an application's status locks the affected adopters first, then the animal, then the application (K20). This applies to approve, reject, withdraw, ban, archive, handover and cancel reservation.
- A service may use the repositories of another module (for example, the Admin User Service locks Pending applications through its repository, and the Animal Service locks the animal with `application_repository.lock_animal`) but never calls another module's router.
- A common exception handler converts service errors into the error body `{status, error, message}` with the status codes defined in the OpenAPI contract (400, 401, 403, 404, 409, 422).

### 5.3 Single-Page Application Components

The React application has no business rules (Section 4). Its components decide only what a user sees; the API checks every request again.

```mermaid
flowchart LR
    subgraph spa["Single-Page Application [Container: React]"]
        routes["<b>Routes</b><br/>App.jsx<br/>18 screens + error pages"]
        guards["<b>Route Guards</b><br/>auth/RequireAuth.jsx<br/>auth/RequireRole.jsx<br/>auth/routeAccess.js"]
        session["<b>Session</b><br/>auth/session.js<br/>auth/AuthProvider.jsx<br/>token, user, expiry"]
        pages["<b>Pages</b><br/>pages/<br/>one page per screen"]
        api["<b>API Modules</b><br/>api/*.js<br/>one module per resource"]
        client["<b>API Client</b><br/>api/client.js<br/>apiRequest()"]
    end
    backend["<b>API Application</b><br/>[Container: FastAPI]"]

    routes --> guards
    guards -- "Reads role" --> session
    guards --> pages
    pages --> api
    api --> client
    client -- "Adds Bearer token;<br/>401 ends the session" --> session
    client -- "JSON over HTTP, /api/*" --> backend

    classDef component fill:#85bbf0,stroke:#5d82a8,color:#000000
    classDef container fill:#438dd5,stroke:#2e6295,color:#ffffff
    class routes,guards,session,pages,api,client component
    class backend container
    style spa fill:#ffffff,stroke:#444444,stroke-dasharray: 5 5
```

| Component | Files | Responsibility |
|---|---|---|
| Routes | `App.jsx`, `auth/HomeRedirect.jsx`, `auth/roles.js` | Maps the 18 screens of `docs/09-ui-ux.md` to URLs. Public routes (`PUBLIC_PATHS`): `/`, `/login`, `/register`, `/error/:code` and the not-found route `*`. `/` sends a signed-in user to the home page of their role (`ROLE_HOME`: Adopter `/animals`, Shelter Owner `/shelter/profile`, Admin `/admin/shelter-requests`). |
| Route Guards | `auth/RequireAuth.jsx`, `auth/RequireRole.jsx`, `auth/routeAccess.js` | `RequireAuth` sends users without a session to `/login` and keeps the requested page, so after login the user returns to it; after an expired session the Login screen shows "Your session has expired". `RequireRole` looks up the route in the explicit access table `ROUTE_ACCESS`; a route without an entry, or a role not listed, goes to `/error/403`. A unit test fails if a route in `App.jsx` has no entry. |
| Session | `auth/session.js`, `auth/AuthProvider.jsx` | Stores the session in `localStorage` under five keys: `pawradise_token`, `pawradise_user`, `pawradise_expires_at`, `pawradise_session_id` and `pawradise_session_end`, which tells the other open tabs that the session ended and why (logout or expiry). The session ends at logout, when the 30-minute token lifetime is over, or when the API returns 401 for the current token; other open tabs follow the same session. |
| API Client | `api/client.js` | `apiRequest()` sends every request to `/api/*` with `Authorization: Bearer <token>`, turns error responses into `{status, error, message}` and ends the session on 401 only when the request was sent with the current token; a late 401 for an older token (for example after the user logged in again) does not log the user out. |
| API Modules | `api/*.js` | One module per resource (animals, applications, shelters, admin users, …), mapped to the OpenAPI operations. |
| Pages | `pages/` | One page per screen; forms validate input before sending (for example the BR-06 document fields), and the API validates it again. |

Role access follows `docs/09-ui-ux.md`. The Admin can open Screen 9 to archive listings and Screen 14 to see the history (K25). Shelter Owners cannot open Screens 3 – 4 (V2, also decided in K25); they see their own animals on Screen 9.

---

## 6. Domain Model

### 6.1 Class Diagram

```mermaid
classDiagram
    class User {
        +int id
        +string fullName
        +string email
        +string passwordHash
        +UserRole role
        +bool banned
        +datetime createdAt
    }

    class ShelterProfile {
        +int id
        +int ownerUserId
        +string name
        +string address
        +string contactEmail
        +string phone
        +string? description
        +string? operatingHours
        +ShelterRegistrationStatus status
        +datetime createdAt
        +datetime updatedAt
    }

    class Animal {
        +int id
        +int shelterId
        +int? ownerAdopterId
        +string name
        +string species
        +string breed
        +int ageYears
        +string gender
        +string? description
        +AnimalStatus status
        +datetime createdAt
        +datetime updatedAt
    }

    class AnimalImage {
        +int id
        +int animalId
        +string url
    }

    class Application {
        +int id
        +int adopterId
        +int animalId
        +bool livesInApartment
        +string? note
        +ApplicationStatus status
        +datetime createdAt
        +datetime updatedAt
    }

    class ApplicationDocument {
        +int id
        +int applicationId
        +string type
        +string url
    }

    class AnimalStatusHistory {
        +int id
        +int animalId
        +AnimalStatus? previousStatus
        +AnimalStatus newStatus
        +int changedBy
        +datetime changedAt
    }

    class ApplicationStatusHistory {
        +int id
        +int applicationId
        +ApplicationStatus? previousStatus
        +ApplicationStatus newStatus
        +int changedBy
        +datetime changedAt
    }

    class UserRole {
        <<enumeration>>
        ADMIN
        SHELTER_OWNER
        ADOPTER
    }

    class ShelterRegistrationStatus {
        <<enumeration>>
        Pending
        Approved
        Rejected
    }

    class AnimalStatus {
        <<enumeration>>
        Available
        Reserved
        Adopted
        Archived
    }

    class ApplicationStatus {
        <<enumeration>>
        Pending
        Approved
        Rejected
        Withdrawn
    }

    User "1" --> "0..1" ShelterProfile : owns
    ShelterProfile "1" --> "0..*" Animal : lists
    Animal "1" --> "0..*" AnimalImage : has
    User "0..1" --> "0..*" Animal : owns after handover
    User "1" --> "0..*" Application : submits
    Animal "1" --> "0..*" Application : receives
    Application "1" --> "0..*" ApplicationDocument : includes
    Animal "1" --> "0..*" AnimalStatusHistory : records
    Application "1" --> "0..*" ApplicationStatusHistory : records
    User "1" --> "0..*" AnimalStatusHistory : changes
    User "1" --> "0..*" ApplicationStatusHistory : changes
```

Fields marked with `?` are optional (nullable).

### 6.2 Entities

| Entity | Description | Related FR |
|---|---|---|
| User | Account of an Admin, Shelter Owner or Adopter. Stores the bcrypt password hash and the ban flag. | FR-01, FR-02, FR-06 |
| ShelterProfile | Shelter information submitted by a Shelter Owner (contact details, description, operating hours), with its registration status. | FR-03, FR-04, FR-07 |
| Animal | Animal listing of a shelter, with its current status and, after handover, its adopter. | FR-05, FR-08, FR-09, FR-12 – FR-15 |
| AnimalImage | One public image URL of an animal. | FR-08 |
| Application | Adoption application of an adopter for one animal. | FR-10, FR-11, FR-16 – FR-20 |
| ApplicationDocument | One document link (type and URL) submitted with an application. | FR-11, FR-16, FR-20 |
| AnimalStatusHistory | Immutable record of one animal status change. | FR-21 |
| ApplicationStatusHistory | Immutable record of one application status change. | FR-21 |

### 6.3 Relationships

| Relationship | Multiplicity | Meaning |
|---|---|---|
| User – ShelterProfile | 1 – 0..1 | A Shelter Owner has at most one shelter profile (a second profile returns 409). Admins and Adopters have none. |
| ShelterProfile – Animal | 1 – 0..* | A shelter lists many animals; each animal belongs to one shelter. |
| Animal – AnimalImage | 1 – 0..* | An animal has many image URLs. |
| User – Animal | 0..1 – 0..* | After handover, the adopter becomes the owner of the animal (`ownerAdopterId`). |
| User – Application | 1 – 0..* | An adopter submits many applications. |
| Animal – Application | 1 – 0..* | An animal receives many applications. |
| Application – ApplicationDocument | 1 – 0..* | Documents are submitted with one application and belong only to it. |
| Animal – AnimalStatusHistory | 1 – 0..* | Every animal status change is recorded. |
| Application – ApplicationStatusHistory | 1 – 0..* | Every application status change is recorded. |
| User – status history | 1 – 0..* | `changedBy` refers to the user who made the change. |

### 6.4 Design Notes

1. **Domain model vs. API schemas.** The entities match the OpenAPI schemas `User`, `ShelterProfile`, `Animal`, `Application`, `ApplicationDocument` and `StatusChange`. Request and response schemas such as `NewAnimal`, `LoginRequest` or `ApprovalResult` are data transfer objects and are not stored.
2. **Fields not exposed by the API.** `passwordHash` is stored but never returned in any API response (NFR-02).
3. **Lists stored as rows.** `Animal.imageUrls` and `Application.documents` are lists in the API; in the database each URL or document is one row (`AnimalImage`, `ApplicationDocument`).
4. **Separate status history tables (ADR-07).** Animal and application status changes are stored in two tables, so each record has a foreign key to an existing animal or application. The API still returns a single `StatusChange` schema (`entityType`, `entityId`); the backend maps rows from both tables to it. Animals and applications are never hard-deleted, so the foreign keys do not block normal operations.
5. **Nullable fields.** `ownerAdopterId` is empty until handover. `description`, `operatingHours` and `note` are optional texts. `previousStatus` is empty for the first record of an entity (for example, `null → Pending`).
6. **BR-08 adoption limit.** When an application is approved, the animal becomes Reserved but `ownerAdopterId` stays empty; it is set only at handover (Reserved → Adopted). Therefore the limit of three animals is counted through the adopter's **Approved applications whose animal is Reserved or Adopted**, not through `ownerAdopterId` alone.

---

## 7. Database Schema (ER Diagram)

The database schema implements the domain model (Section 6) in MySQL with the InnoDB engine (ADR-04). Table and column names use `snake_case`; the API uses `camelCase` (for example, `owner_adopter_id` ↔ `ownerAdopterId`). The SQLAlchemy models map between the two.

```mermaid
erDiagram
    users {
        bigint id PK
        varchar full_name
        varchar email UK
        varchar password_hash
        enum role "ADMIN, SHELTER_OWNER, ADOPTER"
        boolean banned
        datetime created_at
    }

    shelter_profiles {
        bigint id PK
        bigint owner_user_id FK, UK
        varchar name
        varchar address
        varchar contact_email
        varchar phone
        text description "nullable"
        varchar operating_hours "nullable"
        enum status "Pending, Approved, Rejected"
        datetime created_at
        datetime updated_at
    }

    animals {
        bigint id PK
        bigint shelter_id FK
        bigint owner_adopter_id FK "nullable, set at handover"
        varchar name
        varchar species
        varchar breed
        int age_years
        varchar gender
        text description "nullable"
        enum status "Available, Reserved, Adopted, Archived"
        datetime created_at
        datetime updated_at
    }

    animal_images {
        bigint id PK
        bigint animal_id FK
        varchar url
    }

    applications {
        bigint id PK
        bigint adopter_id FK
        bigint animal_id FK
        boolean lives_in_apartment
        text note "nullable"
        enum status "Pending, Approved, Rejected, Withdrawn"
        datetime created_at
        datetime updated_at
    }

    application_documents {
        bigint id PK
        bigint application_id FK
        varchar type
        varchar url
    }

    animal_status_history {
        bigint id PK
        bigint animal_id FK
        enum previous_status "nullable"
        enum new_status
        bigint changed_by FK
        datetime changed_at
    }

    application_status_history {
        bigint id PK
        bigint application_id FK
        enum previous_status "nullable"
        enum new_status
        bigint changed_by FK
        datetime changed_at
    }

    users ||--o| shelter_profiles : "owns"
    shelter_profiles ||--o{ animals : "lists"
    users |o--o{ animals : "owns after handover"
    animals ||--o{ animal_images : "has"
    users ||--o{ applications : "submits"
    animals ||--o{ applications : "receives"
    applications ||--o{ application_documents : "includes"
    animals ||--o{ animal_status_history : "records"
    applications ||--o{ application_status_history : "records"
    users ||--o{ animal_status_history : "changes"
    users ||--o{ application_status_history : "changes"
```

`PK` = primary key, `FK` = foreign key, `UK` = unique key.

### 7.1 Tables

| Table | Entity | Key constraints |
|---|---|---|
| `users` | User | `email` is unique. `role` and `banned` are read on every protected request (ADR-05). |
| `shelter_profiles` | ShelterProfile | `owner_user_id` is unique: one profile per Shelter Owner (a second profile returns 409). |
| `animals` | Animal | `shelter_id` is required. `owner_adopter_id` is nullable and set only at handover (Section 6.4). |
| `animal_images` | AnimalImage | One row per image URL. |
| `applications` | Application | `adopter_id` and `animal_id` are required. |
| `application_documents` | ApplicationDocument | One row per document link. |
| `animal_status_history` | AnimalStatusHistory | Insert-only (ADR-07, BR-09). |
| `application_status_history` | ApplicationStatusHistory | Insert-only (ADR-07, BR-09). |

### 7.2 Design Rules

1. **Identifiers.** All primary keys are `BIGINT AUTO_INCREMENT`, matching the `int64` identifiers in the OpenAPI contract.
2. **Enumerations.** Roles and statuses are stored as MySQL `ENUM` columns with exactly the values of the enumerations in Section 6.1, so invalid values are rejected by the database.
3. **Time.** All `datetime` columns store UTC. `created_at` is set on insert; `updated_at` is set on every update. The API returns every timestamp in ISO 8601 with the `Z` suffix (for example `2026-12-19T14:32:00Z`), so the browser shows it in the user's local time (#141).
4. **No hard deletes.** All foreign keys use `ON DELETE RESTRICT`. Animals are archived, applications change status, and users are banned; no row with history is deleted (BR-09).
5. **Immutable history.** The application only inserts into the two history tables; no update or delete statement is issued for them.
6. **Passwords.** `password_hash` stores the bcrypt hash only (ADR-05, NFR-02).

### 7.3 Indexes

InnoDB creates an index for every primary key, unique key and foreign key. The following additional indexes support the main queries:

| Index | Supports |
|---|---|
| `animals (status, species, age_years)` | Browsing and filtering available animals (FR-13, FR-14, NFR-01) |
| `applications (animal_id, status)` | Listing applications of an animal and auto-rejecting competing Pending applications (FR-10, FR-19, BR-02) |
| `applications (adopter_id, status)` | Listing an adopter's applications and counting Approved applications for BR-08 (FR-17, FR-20) |

---

## 8. Sequence Diagrams

The API-level flows F1 – F8 (registration, browsing and applying, approval, concurrent approval, handover, withdrawal, rejection, ban) are specified in `docs/03-api-flows.md`. This section shows how the components of Section 5 work together inside the API Application for the three flows with the most architectural impact.

### 8.1 Authenticated Request

Every protected request passes through the Security Dependencies before a service is called (ADR-05).

```mermaid
sequenceDiagram
    autonumber
    actor U as User (browser)
    participant N as Nginx
    participant R as Router
    participant SD as Security Dependencies
    participant RP as Repositories
    participant DB as MySQL
    participant S as Service

    U->>N: Request with Authorization: Bearer <token>
    N->>R: Forward /api/ request
    R->>SD: Resolve current user
    SD->>SD: Verify JWT signature and expiry
    alt Token missing, invalid or expired
        SD-->>U: 401 Unauthorized
    end
    SD->>RP: Load user (and shelter profile)
    RP->>DB: SELECT user, shelter profile
    DB-->>RP: Rows
    RP-->>SD: User, role, banned, shelter status
    alt Wrong role, banned (where required) or shelter not Approved (K2)
        SD-->>U: 403 Forbidden
    end
    SD-->>R: Current user
    R->>S: Call service operation
    S-->>R: Result or domain error
    R-->>U: 2xx response or {status, error, message}
```

The user is loaded from the database on every request, so a ban or a change of the shelter registration status takes effect immediately, not at token expiry.

### 8.2 Approve an Application

The approval is the most critical transaction of the system (BR-02, BR-05, BR-06, BR-08, BR-09; ADR-04). It corresponds to flows F3 and F4 in `docs/03-api-flows.md`.

```mermaid
sequenceDiagram
    autonumber
    actor SO as Shelter Owner
    participant R as Applications Router
    participant AS as Application Service
    participant RP as Repositories
    participant DB as MySQL

    SO->>R: POST /applications/{id}/approve
    Note over R: Security Dependencies: role SHELTER_OWNER,<br/>shelter Approved (K2)
    R->>AS: approve(applicationId, currentUser)
    AS->>RP: BEGIN transaction
    AS->>RP: Lock adopters: applicant and all adopters<br/>with a Pending application for the animal (K20)
    RP->>DB: SELECT … FROM users WHERE id IN (…) ORDER BY id FOR UPDATE
    AS->>RP: Lock animal row
    RP->>DB: SELECT … FROM animals WHERE id = ? FOR UPDATE
    alt Animal belongs to another shelter
        AS->>RP: ROLLBACK
        AS-->>R: Forbidden
        R-->>SO: 403 Forbidden
    end
    AS->>RP: Lock application row
    RP->>DB: SELECT … FROM applications WHERE id = ? FOR UPDATE
    AS->>AS: Re-check: application Pending, animal Available
    alt Animal no longer Available or application not Pending
        AS->>RP: ROLLBACK
        AS-->>R: Conflict
        R-->>SO: 409 Conflict
    end
    AS->>AS: Check required documents (BR-05, BR-06)
    AS->>RP: Count adopter's Approved applications<br/>whose animal is Reserved or Adopted (BR-08)
    RP->>DB: SELECT COUNT(…) … FOR SHARE (locking read, K21)
    alt Documents missing or limit of three reached
        AS->>RP: ROLLBACK
        AS-->>R: Unprocessable
        R-->>SO: 422 Unprocessable Content
    end
    AS->>RP: Application → Approved, animal → Reserved
    AS->>RP: Lock other Pending applications for the animal (ascending ID)
    AS->>RP: Other Pending applications → Rejected (FR-19, BR-02)
    AS->>RP: Record all status changes (history_repository, BR-09)
    RP->>DB: INSERT INTO application_status_history, animal_status_history
    AS->>RP: COMMIT (locks released)
    AS-->>R: ApprovalResult
    R-->>SO: 200 OK
```

- Locks follow the common order of K20: `users` rows first (in ascending ID order), then the animal, then the applications. The competing adopters are locked too, because rejecting their applications makes InnoDB lock their `users` rows through the foreign key; locking them first prevents deadlocks between concurrent approvals of the same animal (ADR-04).
- All checks are repeated **after** the locks are acquired, with locking reads (K21). A second request for the same animal waits for the first one and then returns 409; a concurrent approval for another animal of the same adopter waits for the adopter lock and then returns 422 if the limit is reached.
- The shelter-ownership check (403) is done after the animal row is locked, because the animal's shelter is only known from that row.
- The status changes and their history records are committed together or not at all.
- Implementation: `application_service.approve` in `backend/app/services/application_service.py`; the locking reads are in `backend/app/repositories/application_repository.py`.

### 8.3 Ban an Adopter

Banning an adopter and rejecting their Pending applications happen in one transaction (BR-07, flow F8). The Admin User Service does the whole operation itself through its repository; it does not call the Application Service.

```mermaid
sequenceDiagram
    autonumber
    actor A as Admin
    participant R as Admin User Router
    participant US as Admin User Service
    participant RP as Repositories
    participant DB as MySQL

    A->>R: POST /admin/users/{userId}/ban
    Note over R: Security Dependencies: role ADMIN
    R->>US: ban_user(userId, adminId)
    US->>RP: Lock user row (K20: users first)
    RP->>DB: SELECT … FROM users WHERE id = ? FOR UPDATE
    alt User not found, an Admin, or already banned
        US->>RP: ROLLBACK
        US-->>R: NotFound / Forbidden / Conflict
        R-->>A: 404 / 403 / 409
    end
    opt User is an Adopter
        US->>RP: Lock the adopter's Pending applications (ascending ID)
        RP->>DB: SELECT … FROM applications WHERE adopter_id = ? AND status = 'Pending' ORDER BY id FOR UPDATE
        US->>RP: Pending applications → Rejected (BR-07)
        US->>RP: INSERT history rows (changedBy = Admin, BR-09)
        Note over US: Approved applications stay unchanged
    end
    US->>RP: Set banned = true
    US->>RP: COMMIT
    US-->>R: User and IDs of the rejected applications
    R-->>A: 200 OK (BanUserResult)
```

- The ban locks the same adopter row as the approval transaction (8.2), so a ban and an approval for the same adopter cannot interleave: either the approval commits first and stays Approved, or the application is already Rejected and the approval returns 409. This is verified by the MySQL tests in `backend/tests/test_ban_approval_mysql.py`.
- The ban does not change animals, so it takes only the `users` and `applications` locks, in the order of K20.
- From the next request on, the Security Dependencies reject the banned user with 403 (Section 8.1).
- Unban (`unbanUser`) only sets `banned = false`; rejected applications stay Rejected.
- Implementation: `ban_user` and `unban_user` in `backend/app/services/admin_user_service.py`.

---

## 9. State Diagrams

Status values are stored as enumerations (Section 7.2). Every transition is triggered by exactly one API operation or automatic rule and is recorded in the status history (BR-09). A request for a transition that is not shown below returns 409 Conflict.

### 9.1 Animal

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Available: createAnimal (FR-08)
    Available --> Reserved: approveApplication (FR-11, BR-02, BR-04)
    Reserved --> Adopted: recordHandover (FR-12, sets ownerAdopterId)
    Reserved --> Available: cancelReservation (K35)
    Available --> Archived: archiveAnimal (FR-05, FR-09)
    Adopted --> [*]
    Archived --> [*]
```

| Transition | Trigger | Condition |
|---|---|---|
| – → Available | `createAnimal` | Shelter profile Approved (K2) |
| Available → Reserved | `approveApplication` | Inside the approval transaction (Section 8.2) |
| Reserved → Adopted | `recordHandover` | Physical handover; sets `ownerAdopterId` (BR-04) |
| Reserved → Available | `cancelReservation` | Owning shelter only, when the handover will not happen (K35). The Approved application becomes Rejected in the same transaction (Section 9.2). |
| Available → Archived | `archiveAnimal` | Owning shelter or Admin (moderation, FR-05; Admin from Screen 9, K25). Pending applications for the animal are rejected in the same transaction (Section 9.2). |

Adopted and Archived are final states. Reserved and Adopted animals cannot be archived. If the handover does not happen, the shelter owner cancels the reservation and the animal is Available again (K35, closes OI-01 in `docs/02-vision-boundary.md`, Section 11).

### 9.2 Adoption Application

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Pending: submitApplication (FR-16)
    Pending --> Approved: approveApplication (FR-11, FR-20)
    Pending --> Rejected: rejectApplication (FR-11)
    Pending --> Rejected: automatic – another application approved (FR-19, BR-02)
    Pending --> Rejected: automatic – adopter banned (BR-07)
    Pending --> Rejected: automatic – animal archived (FR-05, FR-09)
    Pending --> Withdrawn: withdrawApplication (FR-18, BR-03)
    Approved --> Rejected: cancelReservation (K35)
    Approved --> [*]
    Rejected --> [*]
    Withdrawn --> [*]
```

| Transition | Trigger | Condition |
|---|---|---|
| – → Pending | `submitApplication` | Adopter not banned; animal Available; required documents for apartment and dog (BR-06); no other Pending application of the same adopter for the same animal, otherwise 409 (K23) |
| Pending → Approved | `approveApplication` | Documents complete; adoption limit not reached (BR-05, BR-08) |
| Pending → Rejected | `rejectApplication` | Shelter owner decision |
| Pending → Rejected | automatic | Another application for the same animal is approved (BR-02) |
| Pending → Rejected | automatic | The adopter is banned (BR-07) |
| Pending → Rejected | automatic | The animal is archived; the archive transaction locks the affected adopters first (K20) |
| Pending → Withdrawn | `withdrawApplication` | Only the adopter who submitted it (BR-03) |
| Approved → Rejected | `cancelReservation` | Owning shelter cancels the reservation of the Reserved animal (K35). Applications rejected earlier stay Rejected. |

Only Pending applications can change status, with one exception: an Approved application becomes Rejected when its reservation is cancelled (K35). Rejected and Withdrawn are final; Approved is final once the handover is recorded. A final application does not block a new one: after Withdrawn or Rejected, the adopter can apply for the same animal again as long as it is Available (K23).

### 9.3 Shelter Registration

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Pending: createShelterProfile (FR-03, FR-07)
    Pending --> Approved: approveShelterRegistration (FR-04)
    Pending --> Rejected: rejectShelterRegistration (FR-04)
    Approved --> [*]
    Rejected --> [*]
```

| Transition | Trigger | Condition |
|---|---|---|
| – → Pending | `createShelterProfile` | Shelter Owner without a profile (a second profile returns 409) |
| Pending → Approved | `approveShelterRegistration` | Admin only |
| Pending → Rejected | `rejectShelterRegistration` | Admin only |

Approved and Rejected are final states. A rejected shelter cannot apply again (decision K3). Only an Approved shelter can manage animals and applications (decision K2).

---

## 10. Deployment Diagram

The system is deployed with Docker Compose on a single host (ADR-06, decision K8). The diagram uses UML deployment notation: devices, execution environments and deployed artifacts.

```mermaid
flowchart LR
    subgraph client["User device «device»"]
        browser["<b>Web Browser</b><br/>«execution environment»<br/>Runs the React SPA"]
    end

    subgraph host["Docker Host «device»<br/>Linux or Windows with Docker Compose"]
        subgraph net["Compose network «internal»"]
            fe["<b>frontend</b><br/>«Docker container»<br/>Nginx + React build<br/>user nginx<br/>Port 8080 → host 80"]
            be["<b>backend</b><br/>«Docker container»<br/>FastAPI on Uvicorn<br/>user appuser<br/>Port 8000 (internal)"]
            dbc["<b>db</b><br/>«Docker container»<br/>MySQL (InnoDB)<br/>Port 3306 (internal)"]
        end
        vol[("<b>mysql_data</b><br/>«named volume»")]
        env["<b>.env</b><br/>«configuration file»<br/>Secrets, not committed"]
    end

    ext["<b>External Hosting</b><br/>«external system»<br/>Images and documents"]

    browser -- "HTTP, port 80" --> fe
    fe -- "/api/ → HTTP :8000" --> be
    be -- "TCP :3306" --> dbc
    dbc --- vol
    env -. "Environment variables" .-> be
    env -. "Environment variables" .-> dbc
    browser -. "HTTP/HTTPS URLs" .-> ext

    classDef node fill:#438dd5,stroke:#2e6295,color:#ffffff
    classDef other fill:#999999,stroke:#6b6b6b,color:#ffffff
    class fe,be,dbc,browser node
    class ext,env other
```

### 10.1 Docker Compose Services

| Service | Content | Ports | Depends on | Configuration |
|---|---|---|---|---|
| `frontend` | Nginx (unprivileged image) serving the React build on port 8080; forwards `/api/` to `backend:8000` | `80:8080` (the only port reachable from other machines) | `backend` (healthy) | `frontend/nginx.conf` |
| `backend` | FastAPI application on Uvicorn; on start it applies the Alembic migrations, seeds the Admin account, then starts the API | `8000` on the internal network; `127.0.0.1:8000:8000` on the host for Swagger UI | `db` (healthy) | `DATABASE_URL`, `JWT_SECRET`, `JWT_ALGORITHM` (HS256), `ACCESS_TOKEN_EXPIRE_MINUTES` (30), `ADMIN_EMAIL`, `ADMIN_PASSWORD` |
| `db` | MySQL with InnoDB | `3306` on the internal network only | – | `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_ROOT_PASSWORD`; volume `mysql_data` |

### 10.2 Deployment Rules

1. **Single command.** The whole system starts with `docker compose up --build` (NFR-10).
2. **Secrets.** Real values are kept in `.env`, which is listed in `.gitignore`. The repository contains only `.env.example` with placeholder values.
3. **Persistence.** Database files are stored in the named volume `mysql_data`; stopping or rebuilding containers does not delete data.
4. **Start order.** `depends_on` with `condition: service_healthy` starts the services in the order db → backend → frontend. The `db` health check is `mysqladmin ping`; the `backend` health check calls `GET /api/health`.
5. **Exposure.** Only port 80 is reachable from other machines. The backend port is bound to `127.0.0.1` for Swagger UI on the Docker host itself; the database has no published port (Section 4, security boundaries).
6. **Admin accounts.** Admin users are created by a seed step during deployment, not through public registration (A-03).
7. **Recovery.** Every service has `restart: unless-stopped`: Docker restarts a container that stops unexpectedly, and the health checks hold back the dependent services until it is healthy again. Because the data is in the `mysql_data` volume, `docker compose restart` and `docker compose down` followed by `up` keep all data; only `docker compose down -v` deletes it. Measured: the backend is back after about 3 seconds and MySQL after about 5 seconds (`docs/10-deployment-plan.md`, Section 10).
8. **Schema migrations.** The database schema is created and updated by Alembic (`backend/alembic/`) when the backend starts, not by the application code.
9. **Backup and restore.** `mysqldump` inside the `db` container writes a backup to `backups/` on the host, and `mysql` loads it again; both read the password from the container's environment, so it is never typed on the command line. `backups/` is ignored by Git because a dump contains user data and password hashes (`docs/10-deployment-plan.md`, Section 10.3).
10. **Container security.** The backend runs as the unprivileged user `appuser` and Nginx as `nginx` (port 8080, because ports below 1024 need root). The backend image contains only `app/`, `alembic/` and `alembic.ini`, so tests, local databases and `.env` files never enter an image. Packages are installed without running their install scripts (`pip --only-binary`, `npm ci --ignore-scripts`).

---

## 11. Traceability

### 11.1 Functional Requirements → Components

Each functional requirement (official list FR-01 – FR-21, see `docs/02-vision-boundary.md` Section 5 and `docs/07-srs.md`) is implemented by the components below (Section 5) and stored in the listed tables (Section 7).

| FR | Requirement | Router | Service | OpenAPI operations | Tables |
|---|---|---|---|---|---|
| FR-01 | Register, log in and log out | Auth Router | Auth Service | `registerUser`, `loginUser`, `logoutUser` | `users` |
| FR-02 | Role-based access control | All routers | Security Dependencies | All protected operations | `users`, `shelter_profiles` |
| FR-03 | Shelter registration requests (submitted by the Shelter Owner, viewed by the Admin) | Shelters Router, Admin Shelter Router | Shelter Service, Admin Shelter Service | `createShelterProfile`, `listShelterRegistrationRequests` | `shelter_profiles` |
| FR-04 | Approve or reject shelter registration requests | Admin Shelter Router | Admin Shelter Service | `approveShelterRegistration`, `rejectShelterRegistration` | `shelter_profiles` |
| FR-05 | Remove or archive inappropriate listings | Animals Router | Animal Service | `archiveAnimal` | `animals`, `animal_status_history`, `applications`, `application_status_history` |
| FR-06 | Ban or unban users (BR-07) | Admin User Router | Admin User Service | `listUsers`, `banUser`, `unbanUser` | `users`, `applications`, `application_status_history` |
| FR-07 | Create and update the shelter profile | Shelters Router | Shelter Service | `createShelterProfile`, `getMyShelterProfile`, `updateMyShelterProfile` | `shelter_profiles` |
| FR-08 | Add animal listings with image URLs | Animals Router | Animal Service | `createAnimal` | `animals`, `animal_images`, `animal_status_history` |
| FR-09 | Update or archive animal listings | Animals Router | Animal Service | `updateAnimal`, `archiveAnimal` | `animals`, `animal_images`, `animal_status_history` |
| FR-10 | View adoption applications | Applications Router | Application Tracking Service | `listApplications`, `getApplication` | `applications`, `application_documents` |
| FR-11 | Approve or reject adoption applications | Applications Router | Application Service | `approveApplication`, `rejectApplication` | `animals`, `users` (lock), `applications`, both history tables |
| FR-12 | Mark an approved animal as adopted after handover | Handover Router | Handover Service | `recordHandover`; `cancelReservation` if the handover does not happen (K35) | `animals`, `users` (lock), `applications`, both history tables |
| FR-13 | View available animals | Animals Router | Animal Service | `listAnimals` | `animals`, `animal_images` |
| FR-14 | Search and filter by species and age | Animals Router | Animal Service | `listAnimals` | `animals` |
| FR-15 | View detailed animal information | Animals Router | Animal Service | `getAnimal` | `animals`, `animal_images` |
| FR-16 | Submit adoption applications with documents | Applications Router | Application Service | `submitApplication` | `applications`, `application_documents`, `application_status_history` |
| FR-17 | View application statuses and history | Applications Router | Application Tracking Service | `listApplications`, `getApplication` | `applications`, `application_status_history` |
| FR-18 | Withdraw pending applications | Applications Router | Application Tracking Service | `withdrawApplication` | `applications`, `application_status_history` |
| FR-19 | Automatically reject other pending applications when one is approved (BR-02) | Applications Router | Application Service | `approveApplication` | `applications`, `application_status_history` |
| FR-20 | Prevent approval when eligibility requirements are not met (BR-05, BR-06, BR-08) | Applications Router | Application Service | `approveApplication` | `applications`, `application_documents`, `animals`, `users` (lock) |
| FR-21 | Maintain status history | Status History Router, Applications Router | Status History Service (read), Application Tracking Service (read); every status-changing service writes the history (Section 5.2) | `getAnimalStatusHistory`, `getApplication` | both history tables |

All status history rows are written through `history_repository` inside the transaction of the change. Every protected operation also passes through the Security Dependencies (Section 8.1). The K2 gate (Approved shelter profile) applies to FR-08 – FR-12, including the approval rules FR-19 and FR-20.

### 11.2 Non-Functional Requirements → Architecture

| NFR | Quality attribute | Architectural support |
|---|---|---|
| NFR-01 | Performance | Layered backend with direct SQL access through repositories; indexes for browsing and filtering (Section 7.3) |
| NFR-02 | Password security | bcrypt with work factor 12; hash never returned (ADR-05, Section 7.2) |
| NFR-03 | Authentication and authorization | JWT, Security Dependencies with role, ban and K2 checks on every request (ADR-05, Section 8.1) |
| NFR-04 | Usability | Role-specific screens mapped one-to-one to OpenAPI operations; confirmation dialogs for destructive actions; the frontend redirects to the login screen on 401 (Section 4; screen list in `docs/09-ui-ux.md`) |
| NFR-05 | Consistent error handling | Common error body `{status, error, message}` from one exception handler (ADR-03, Section 5.2) |
| NFR-06, NFR-07 | Browser support, responsive UI | React single-page application served by Nginx; responsive layouts defined in `docs/09-ui-ux.md` (Section 4) |
| NFR-08 | Consistency under concurrency | InnoDB row locking in a fixed order, re-checks after locking (ADR-04, Section 8.2) |
| NFR-09 | Audit trail | Insert-only history tables with foreign keys, written in the same transaction (ADR-07, Section 7.2) |
| NFR-10 (team-defined) | Deployability | Docker Compose, single command, Nginx as the single entry point (ADR-06, Section 10) |

NFR-01 – NFR-09 come from the official requirements list; NFR-10 was added by the team to make the single-command Docker Compose deployment measurable. The full list of NFRs, their measurable targets and verification methods is specified in `docs/08-nfr.md`.

### 11.3 Business Rules → Components

| Rule | Enforced in |
|---|---|
| BR-01 | Application Service (multiple applications allowed) |
| BR-02 | Application Service – approval transaction (Section 8.2) |
| BR-03 | Application Tracking Service – withdraw |
| BR-04 | Application Service (Reserved) and Handover Service (Adopted at handover) |
| BR-05, BR-06 | Application Service – submit and approve (the frontend form checks BR-06 too, the API decides) |
| BR-07 | Security Dependencies (banned users) and Admin User Service (Section 8.3) |
| BR-08 | Application Service – count after adopter lock (Sections 6.4, 8.2) |
| BR-09 | Every status-changing service, through `history_repository` in the same transaction; insert-only history tables (ADR-07) |

### 11.4 Verification of the Architecture

The architectural decisions are checked automatically on every pull request (`.github/workflows/ci.yml`). The final results are recorded in `docs/12-final-test-report.md`.

| What is verified | How | Evidence |
|---|---|---|
| Business rules and layers (ADR-02) | Backend unit and API tests with pytest on SQLite | 344 tests, 98 % statement coverage |
| Row locking and lock order (ADR-04, K20, K21) | Concurrency tests against MySQL 8.0 (SQLite has no row locks); a separate CI job fails if any of them is skipped | 340 tests: `test_approval_quota_mysql.py`, `test_ban_approval_mysql.py`, `test_admin_*_mysql.py` |
| Route guards and session (Section 5.3) | Frontend unit tests with `node:test` | 267 tests, including a test that every route has an access entry |
| End-to-end flows (FR-01 – FR-21) | Playwright against the real API: adoption flow, roles, BR-06, K23, BR-07, cancel dialogs | `e2e/`; HTML and JUnit reports as CI artifacts |
| Deployment (ADR-06, NFR-10) | Three clean `docker compose up --build` runs each on Windows and Linux | `qa/portability.py`, `qa/README.md` |
| Recovery (K30) | Ending the backend or MySQL process, `down`/`up`, backup and restore, measured by hand | `docs/10-deployment-plan.md`, Section 10 |
| Code quality and technical debt | SonarQube Cloud analysis on every pull request | Quality gate passed; Reliability, Security and Maintainability A; results in `docs/15-technical-debt-report.md` |

---

## 12. Trade-offs and Known Limitations

Each decision in Section 2 was taken for the size and scope of this project. The table records what the team gave up and what would change if the system grew.

| Topic | Choice and its cost | Evidence or risk | Next step if needed |
|---|---|---|---|
| No pagination | `GET /animals` returns all matching animals in one response; simple for the client and the contract | 1,000 animals: p95 171 ms alone, 1.82 s while other test suites shared the host (`docs/12-final-test-report.md`) | Add `limit` and `offset` with a total count to `listAnimals` |
| Stateless JWT (ADR-05) | No session table and no refresh token (K9); logout only deletes the token in the browser | A copied token stays valid until it expires (at most 30 minutes); a ban still works at once because the user is loaded on every request | Token deny-list or short tokens with refresh tokens |
| Pessimistic locking (ADR-04) | Correct under concurrency without retry logic | Approvals for the same animal or the same adopter wait for each other; verified with MySQL tests | Acceptable for the expected load; measure before changing |
| Modular monolith (ADR-01) | One transaction across modules; module boundaries are kept by convention and review | Example: the Admin User Service rejects applications through its own repository instead of the Application Service (Section 5.2) | Enforce import rules with a linter if the team grows |
| Tests on SQLite in the main CI job | Fast tests without a database server | SQLite does not lock rows, so locking is proven only by the MySQL job (Section 11.4) | – |
| External URLs for images and documents | No file storage, upload or virus scanning in the system | A link can break; the frontend shows a placeholder image | File storage service with upload validation |
| Open items | Safari was not tested (WebKit only). OI-01 (no way out of Reserved) was closed by K35. | Recorded in `docs/12-final-test-report.md` and `docs/02-vision-boundary.md` | Test on macOS Safari |
