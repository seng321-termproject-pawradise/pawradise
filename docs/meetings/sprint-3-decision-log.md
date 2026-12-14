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
| K17 | Review responsibilities | Every pull request needs one approval before merge. Reviewers by area: backend Lead Software Architect, frontend Fatma Nur Kodak, tests QA Engineer, CI and Docker DevOps Engineer. A reviewer who requested changes re-reviews after the fix. | Pull requests, branch protection on `develop` |
| K18 | Ban and unban conflicts | Banning a user who is already banned, or unbanning a user who is not banned, returns 409 Conflict (as defined in OpenAPI for `banUser` and `unbanUser`). | US-04, `banUser`, `unbanUser` |
| K19 | Admin accounts cannot be banned | An admin cannot ban an admin account, including their own: the request returns 403 Forbidden with "Admin accounts cannot be banned." Admin accounts are created only by the seed (A-03), so banning the only admin would lock everyone out of administration. | US-04, `banUser` |
| K20 | Common lock order | Operations that lock rows use the same order: users → animals → applications (`SELECT ... FOR UPDATE`), and lock several applications in ascending ID order. Ban: lock the user, then the adopter's Pending applications, reject them and write the history in one transaction (BR-07, BR-09). Approval (US-14): lock the adopter, then the animal, then the application, and re-check after locking: not Pending → 409, BR-08 limit reached → 422. A banned adopter has no Pending applications because the ban rejects them in the same transaction, so this case is covered by the "not Pending" 409. The same order prevents deadlocks and serializes concurrent approvals for the same adopter (BR-08). An operation that changes the status of an application also locks that application's adopter (`users` row) first, because the status change makes InnoDB check the adopter foreign key and take a shared lock on that row. Approval therefore locks all adopters with a Pending application for the animal, in ascending ID order, before the animal (found by the QA MySQL test for concurrent approvals of the same animal, #99). | US-04 (#95), US-14 (#98) |
| K21 | Locking reads after locking | After the locks of K20 are taken, every re-check reads with a locking read (`SELECT ... FOR UPDATE` or `FOR SHARE`). A plain `SELECT` in MySQL can return an older snapshot inside the transaction (REPEATABLE READ), so a check could pass on stale data; this caused the BR-08 quota bug found by the QA MySQL test in US-14 (#99). Applies to every state-changing operation: approval, ban, archive, and handover. | US-14 (#99), US-04 (#100), US-08, US-09 |
| K22 | Animal listing by role | `GET /animals` returns animals by role. Adopter: only Available animals; any other `status` value returns 403. Shelter Owner: only the animals of their own Approved shelter (403 otherwise, K2); all statuses unless `status` is given. Admin: all animals; all statuses unless `status` is given. Filters: species (case-insensitive), minAge/maxAge (inclusive), status; no name, breed or location search. `GET /animals/{animalId}` is not filtered by status, because Screens 4, 7, 11 and 13 also show Reserved, Adopted and Archived animals. | US-10 (#128), US-11 (#126), Screen 9 |
| K23 | One Pending application per adopter and animal | An adopter who already has a Pending application for an animal cannot submit another one for the same animal: 409 Conflict "You already have a pending application for this animal." Applying again after a Withdrawn or Rejected application is allowed. The check is a locking read after the adopter lock (K20, K21), so simultaneous requests of the same adopter cannot create two Pending applications. Approved by the Product Owner. | US-12 (#130) |
| K24 | Final merge order and code freeze | To stop repeated `App.jsx` conflicts, the remaining frontend pull requests are merged by the Lead Software Architect in a fixed order (#110 → #117 → #119 → #138 → #136); no other frontend pull request is merged meanwhile. Code freeze on 13 December 2026 at 22:00: after it only critical bug fixes are merged into `develop`, followed by the final end-to-end test, the `sprint-3` release and the submission. | Pull requests #110, #117, #119, #136, #138; release `sprint-3` |
| K25 | Access to Screen 9 and Screens 3–4 | Admin can open Screen 9 (Animal Management) to archive inappropriate listings (US-05), as defined in `docs/09-ui-ux.md` (V1). For Admin the screen shows only Archive and Status History; Add animal, Edit and Handover are hidden, and the API returns 403 for them. Shelter Owners cannot open Screens 3 and 4 (V2), as defined in `docs/09-ui-ux.md`. Decided by the Product Owner. | US-05, Screen 9, `frontend/src/auth/routeAccess.js` (#135) |

## Task Assignment

| Member | Role | User stories | Screens | Other work |
|---|---|---|---|---|
| Işıl Gültekin | ARCH | US-01, US-14 | 13, 16, 17, 18 | Repository skeleton (`backend/` FastAPI with Router → Service → Repository, `frontend/` React), SQLAlchemy models, authentication, code standards, review of critical pull requests |
| Fatma Nur Kodak | IMPL | US-10, US-11, US-12 | 1, 2, 3, 4, 5 | Shared frontend components and API client, frontend auth state (token storage, role-based route guards, sidebar) |
| İlayda Erşin | PO | US-05, US-07, US-08 | 10, 11 | MVP scope approval, backlog owner update, story issues |
| Şevval Sıla Çelik | SM | US-02, US-06, US-13 | 6, 7, 8, 12 | Error screens (401, 403, 404, 409, 422), board, tracking, decision log, RACI, `CONTRIBUTIONS.md`, release, and submission |
| Efekan Coşkun | QA | US-03, US-04 | – | Test plan and test scenarios, test infrastructure, CI test and coverage report, 50 % threshold |
| Aslınur İlay Tekin | DEVOPS | US-09, US-15 | 9, 14, 15 | GitHub Actions workflow, Docker Compose (health checks, admin seed), deployment, link to the running system and README run instructions |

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
| Where the system runs (hosting or local demo) | DevOps Engineer | Decided (29 November 2026): local demo with `docker compose up --build`, a screen recording and README run instructions; online hosting only if time allows |
| What the 50 % coverage includes (backend only, or backend and frontend) | QA Engineer | Decided (6 December 2026): the 50 % threshold applies to the backend application code and is reported in CI. In the frontend, login, role checks, and the main adoption flows are tested separately. |
