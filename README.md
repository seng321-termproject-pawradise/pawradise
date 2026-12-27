# Pawradise – Animal Shelter & Adoption System

## 1. Project Description

Pawradise is a web-based animal shelter and adoption management system designed to connect animal shelters with potential adopters.

The platform provides a centralized environment where shelters can manage animal listings and adoption applications, while adopters can discover animals, submit adoption requests, and track their application statuses.

The system also provides administrative functionalities for managing shelter registrations, user accounts, and inappropriate animal listings.

## 2. Problem Statement

Animal shelters and potential adopters may face difficulties managing adoption processes through fragmented communication channels and manual procedures.

Information about animals may be incomplete or difficult to access, while adoption applications can be challenging to track and manage efficiently.

Pawradise aims to address these problems by providing a centralized platform that makes animal information accessible and adoption processes more organized, transparent, and manageable.

## 3. Main Features

- User registration, login, and logout.
- Role-based access control.
- Shelter registration and approval management.
- Shelter profile management.
- Animal listing creation, updating, and archiving.
- Animal browsing, searching, and filtering by species and age.
- Detailed animal information pages.
- Adoption application submission with required information and documents.
- Adoption application approval, rejection, and withdrawal.
- Automatic rejection of other pending applications when one application is approved.
- Adoption eligibility and document validation.
- User banning and unbanning.
- Animal handover recording.
- Application and animal status history.

## 4. User Roles

The system supports three user roles:

### 4.1 Admin

- View shelter registration requests.
- Approve or reject shelter registration requests.
- Ban or unban users.
- Remove or archive inappropriate animal listings.

### 4.2 Shelter Owner

- Create and update shelter profiles.
- Add animal listings using image URLs.
- Update or archive animal listings.
- View adoption applications.
- Approve or reject adoption applications.
- Record animal handover after adoption approval.

### 4.3 Adopter

- Browse available animals.
- Search and filter animals by species and age.
- View detailed animal information.
- Submit adoption applications with required information and documents.
- View adoption application statuses and history.
- Withdraw pending adoption applications.

## 5. Business Rules

The system follows these main business rules:

- Only one adoption application can be approved for a particular animal.
- When an application is approved, all other pending applications for the same animal are automatically rejected.
- Adopters can withdraw applications only while their status is Pending.
- An animal is marked as Adopted only after physical handover is completed.
- Mandatory documents must be provided before an adoption application can be approved.
- Apartment permission is required for adopters living in apartments who want to adopt a dog.
- Banned adopters cannot submit new adoption applications.
- When an adopter is banned, all their pending applications are automatically rejected. Previously approved applications remain unchanged.
- An adopter cannot have more than three animals with Reserved or Adopted status combined at the same time.
- All application and animal status changes are recorded with the responsible user, previous status, new status, and timestamp.

## 6. Technology Stack

The proposed technology stack is:

| Component | Technology |
|---|---|
| Frontend | React |
| Backend | Python (FastAPI) |
| Database | MySQL |
| ORM | SQLAlchemy |
| Data Validation | Pydantic |
| Authentication | JWT |
| API Architecture | REST API |
| API Specification | OpenAPI |
| Version Control | Git and GitHub |
| Documentation | Markdown |
| API Validation | Swagger Editor |

The technology stack was confirmed in decision K1 (`docs/meetings/sprint-2-decision-log.md`) and is described in `docs/06-architecture.md`.

## 7. Repository Structure

The repository structure is organized as follows:

```text
pawradise/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   └── PULL_REQUEST_TEMPLATE.md
├── backend/
│   ├── alembic/
│   ├── app/
│   │   ├── core/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── routers/
│   │   ├── schemas/
│   │   └── services/
│   └── tests/
├── frontend/
│   └── src/
├── api/
│   └── openapi.yaml
├── docs/
│   ├── meetings/
│   ├── evidence/
│   ├── 01-proposal.md
│   ├── 02-vision-boundary.md
│   ├── 03-api-flows.md
│   ├── 04-backlog.md
│   ├── 05-team-raci.md
│   ├── 06-architecture.md
│   ├── 07-srs.md
│   ├── 08-nfr.md
│   ├── 09-ui-ux.md
│   └── 10-deployment-plan.md
├── docker-compose.yml
├── .env.example
├── CONTRIBUTING.md
├── CONTRIBUTIONS.md
├── LICENSE
└── README.md
```

## 8. Team Members

| Team Member | Role |
|---|---|
| İlay | DevOps Engineer |
| İlayda | Product Owner |
| Işıl | Software Architect |
| Fatma | Implementation Developer |
| Sıla | Scrum Master |
| Efekan | Quality Assurance Engineer |

## 9. Getting Started

### Prerequisites

- Docker Desktop (for the full system)
- Python 3.12 and Node.js 22 (for local development)

### Run the full system with Docker

1. Create your `.env` file and replace the placeholder values (passwords, `JWT_SECRET`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`):

   ```bash
   cp .env.example .env    # Windows: copy .env.example .env
   ```

2. Start everything with one command:

   ```bash
   docker compose up --build
   ```

   The services start in order: `db` (MySQL) → `backend` (FastAPI) → `frontend` (Nginx). Each one waits until the previous one passes its health check. On the very first start MySQL needs about 30 seconds to initialise.

3. Open the application:

   | What | URL |
   |---|---|
   | Web application | http://localhost |
   | API through Nginx | http://localhost/api/health |
   | Swagger UI (local only) | http://127.0.0.1:8000/docs |

4. Log in as admin with `ADMIN_EMAIL` / `ADMIN_PASSWORD` from your `.env`. The admin account is created automatically on startup (A-03); restarting does not create a second one.

Useful commands:

```bash
docker compose ps              # status and health of the services
docker compose logs -f backend # follow the backend logs
docker compose down            # stop (data is kept in the mysql_data volume)
docker compose down -v         # stop and delete all data
```

Crash recovery, data persistence, and database backup and restore: see [`docs/10-deployment-plan.md`](docs/10-deployment-plan.md), Section 10.

### Local development

Backend (uses SQLite by default):

```bash
cd backend
cp ../.env.example .env
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Frontend (requests to `/api` are forwarded to the backend on port 8000):

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

### Tests

```bash
cd backend
pytest --cov=app --cov-report=term-missing
```

### Database changes

After changing a model, create and apply a migration:

```bash
cd backend
alembic revision --autogenerate -m "short description"
alembic upgrade head
```

## 10. Project Documentation

| Document | Description |
|---|---|
| `docs/01-proposal.md` | Project Proposal |
| `docs/02-vision-boundary.md` | System Vision and Boundary |
| `docs/03-api-flows.md` | API Flows |
| `docs/04-backlog.md` | Product Backlog |
| `docs/05-team-raci.md` | Team Roles and RACI Matrix |
| `docs/06-architecture.md` | Architecture Document (ADRs, C4 Model, UML, Database Schema) |
| `docs/07-srs.md` | Software Requirements Specification |
| `docs/08-nfr.md` | Non-Functional Requirements and Verification Plan |
| `docs/09-ui-ux.md` | UI/UX Design, Screens, and User Flows |
| `docs/10-deployment-plan.md` | Docker Compose Deployment Plan |
| [Figma file](https://www.figma.com/design/YkGpE92LK1feJznGD0ni8T/pawradise) | UI/UX Prototypes (screens 1–18 and design system) |
| `api/openapi.yaml` | API Specification |
| `CONTRIBUTING.md` | Contribution Guidelines |
| `CONTRIBUTIONS.md` | Individual Contributions (Sprint 1 and Sprint 2) |
| `docs/meetings/` | Meeting Minutes and Sprint 1 and Sprint 2 Decision Logs |
| `docs/evidence/` | Branch Protection and Swagger Editor Evidence |

## 11. License

This project is licensed under the Apache License, Version 2.0.

See the [LICENSE](LICENSE) file for the full license text.
