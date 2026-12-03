# Sprint 3 Planning and Decision Log (Online)

| Field | Value |
|---|---|
| Sprint | Sprint 3 (MVP, CI/CD, unit tests) |
| Format | Online, in the team's WhatsApp group (no separate meeting was held) |
| Period | 27 November 2026 |
| Work split prepared by | Işıl Gültekin (Lead Software Architect) |
| Changes and approval of the work split | Şevval Sıla Çelik (Scrum Master) |
| Recorded by | Şevval Sıla Çelik (Scrum Master) |
| Sprint 3 submission | 14 December 2026, 23:59 |

The decisions and the task assignment below were agreed in the team group and are recorded here so that they are traceable in the repository.
Dates in the timeline are internal targets and may be updated if needed.
Decision numbers continue from the Sprint 2 decision log (K1 – K9).

## Sprint 3 Goal

Deliver the first working version of Pawradise (MVP) with an automated GitHub Actions pipeline and unit tests that cover at least 50 % of the code.

## Decisions

| # | Topic | Decision | Applied in |
|---|---|---|---|
| K10 | MVP scope | The MVP covers all 15 user stories (US-01 – US-15, FR-01 – FR-21) and all 18 screens of the Figma prototype. The Product Owner confirms the scope through the story issues. | `docs/04-backlog.md`, GitHub Issues |
| K11 | Work split | Every story has one owner. Work is balanced by story points. Where possible, a member implements both the API and the screens of the same feature. Members implement the screens they designed in Figma, except screens 10 and 11, which move to the owner of US-07 and US-08. | Task assignment below |
| K12 | Story ownership in the backlog | The *Owner* column of the backlog means development responsibility. The backlog owners are updated to the Sprint 3 assignment. | `docs/04-backlog.md` |
| K13 | Unit tests and coverage | Every developer writes the unit tests for their own code. The QA Engineer sets up the test infrastructure (pytest, test database) and monitors coverage. The CI pipeline fails when coverage is below 50 % (for example `--cov-fail-under=50`). | Test infrastructure, CI workflow |
| K14 | Issues | "No issue, no branch" also applies to code. Every story and every infrastructure task (skeleton, CI, Docker, test infrastructure, shared frontend components) has its own issue with the `sprint: 3` label. | GitHub Issues, project board |
| K15 | Decision owners | MVP scope: Product Owner. Coverage scope: QA Engineer. Hosting or local demo: DevOps Engineer. Task assignment and issue assignment: Scrum Master, after consulting the Lead Software Architect (technical) and the Product Owner (scope). | `docs/05-team-raci.md`, Section 4.2 |
| K16 | Parallel work on US-14 | US-14 (approval, locking, BR-08) is developed in parallel with test data, so it does not wait for US-12. | US-14 issue |

## Task Assignment

| Member | Role | User stories | Screens | Other work |
|---|---|---|---|---|
| Işıl Gültekin | ARCH | US-01, US-14 | 13, 16, 17, 18 | Repository skeleton (`backend/` FastAPI with Router → Service → Repository, `frontend/` React), SQLAlchemy models, authentication, code standards, review of critical pull requests |
| Fatma Nur Kodak | IMPL | US-10, US-11, US-12 | 1, 2, 3, 4, 5 | Shared frontend components and API client |
| İlayda Erşin | PO | US-05, US-07, US-08 | 10, 11 | MVP scope approval, backlog owner update, story issues |
| Şevval Sıla Çelik | SM | US-02, US-06, US-13 | 6, 7, 8, 12 | Board, tracking, decision log, RACI, `CONTRIBUTIONS.md`, release, and submission |
| Efekan Coşkun | QA | US-03, US-04 | – | Test plan and test scenarios, test infrastructure, coverage report, 50 % threshold |
| Aslınur İlay Tekin | DEVOPS | US-09, US-15 | 9, 14, 15 | GitHub Actions workflow, Docker Compose (health checks, admin seed), deployment |

## Timeline

| Target date | Milestone |
|---|---|
| 1 December 2026 | Repository skeleton, CI pipeline, and authentication (US-01) merged; every other task depends on them |
| 5 December 2026 | US-12 (submit application) merged |
| 7 December 2026 | Core flow: US-07, US-10, US-11, US-12, US-14 |
| 11 December 2026 | Remaining stories and screens |
| 12–14 December 2026 | End-to-end testing, `sprint-3` release, and submission |

## Open Points

| Topic | Decision owner | Status |
|---|---|---|
| Where the system runs (hosting or local demo) | DevOps Engineer | Open |
| What the 50 % coverage includes (backend only, or backend and frontend) | QA Engineer | Open |
