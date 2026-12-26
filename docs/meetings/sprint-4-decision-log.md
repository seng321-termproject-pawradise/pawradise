# Sprint 4 Planning and Decision Log (Online)

| Field | Value |
|---|---|
| Sprint | Sprint 4 (final submission: quality, testing, architecture, demo) |
| Format | Online, in the team's WhatsApp group (no separate meeting was held) |
| Period | 14 December 2026 |
| Plan prepared by | Işıl Gültekin (Lead Software Architect), after comparing the final requirements, the assessment rubric and the repository |
| Recorded by | Şevval Sıla Çelik (Scrum Master) |
| Final submission | 27 December 2026, 23:59 (40 % of the course grade) |

The decisions and the task assignment below were agreed in the team group and are recorded here so that they are traceable in the repository.
Dates in the timeline are internal targets and may be updated if needed.
Decision numbers continue from the Sprint 3 decision log (K10 – K25). K35 and K36 were added on 25 December 2026.

## Sprint 4 Goal

Close the gaps between the Sprint 3 MVP and the final assessment rubric: static analysis and a technical debt report, automated end-to-end tests in CI, an architecture document that matches the final code, a demo that shows deployment, data handling and recovery, and the peer assessment.

## Assessment Rubric (100 points)

| Area | Points |
|---|---|
| Architecture (C4 and UML, consistent with the code) | 25 |
| Requirements and backlog (traceability) | 20 |
| Live demo and Docker (deployment, data handling, recovery) | 20 |
| Architecture defence and questions | 20 |
| Individual contribution and peer assessment | 15 |

The jury can change an individual grade based on the defence, so every member must be able to explain their own contribution.

## Decisions

| # | Topic | Decision | Applied in |
|---|---|---|---|
| K26 | Static analysis | SonarQube Cloud runs in CI and imports the backend coverage. Backend and frontend findings are fixed or justified, and a technical debt report is added. | CI workflow, technical debt report |
| K27 | Automated end-to-end tests | A Playwright suite in the repository covers the main journey (registration → shelter approval → animal → application → approval → handover), the role restrictions and the error cases (BR-06, K23, bans), and runs in CI. Screens get `data-testid` attributes where the tests need them. | `e2e/`, CI workflow, frontend |
| K28 | CI scope and test reports | CI also runs the MySQL tests and the frontend tests, and keeps the test reports as artifacts. | CI workflow |
| K29 | Architecture document | `docs/06-architecture.md` is aligned with the final code: C4 levels 1 – 3, class, ER, sequence, state and deployment diagrams, including K20 – K25 and the frontend authentication. | `docs/06-architecture.md` |
| K30 | Demo and recovery | The Docker demo shows automatic restart after a container failure, data kept after `docker compose down` / `up`, and a database backup and restore command. Docker is verified from a clean clone. The Product Owner prepares the demo story and order. | `README.md`, demo script |
| K31 | Final traceability | The backlog links every user story to its functional requirements, pull requests, tests and screens, with story points and priority. The Product Owner checks all 15 stories against their acceptance criteria. | `docs/04-backlog.md`, acceptance checklist |
| K32 | Freeze and release dates | Code freeze on 23 December (afterwards only critical bug fixes), document freeze on 24 December, demo and defence rehearsal on 25 December, final tag `v1.0.0` and clean-clone check on 26 December, Teams submission on 27 December before noon. | Release `v1.0.0` |
| K33 | Repository rules | The repository history stays intact: no force push and no squash, merge commits as before. "No issue, no branch" and at least one approval per pull request (K17) still apply. Pull requests that touch shared files such as `App.jsx` are merged in order (K24). | All pull requests |
| K34 | Scrum records and peer assessment | The Scrum Master records the stand-ups at the milestones (19, 21 and 23 December) and a retrospective for Sprint 3 and Sprint 4 in this folder, and prepares the peer assessment form. Every member prepares a 2 – 3 minute explanation of their own contribution. | `docs/meetings/`, peer assessment |
| K35 | Cancel a reservation (OI-01) | As the only exception to the code freeze (K32), OI-01 is resolved: only the shelter owner of a Reserved animal with an approved application can cancel the reservation. The animal becomes Available and the approved application Rejected; both changes are written to the status history and follow the K20 lock order (adopter → animal → application). Applications that were rejected automatically earlier stay Rejected; their adopters may apply again (K23). Scope: one backend endpoint, the OpenAPI contract, tests, a button with a confirmation dialog on Screen 15, and the documents. If the backend, contract and tests are not merged by 26 December 12:00, OI-01 is documented as a known limitation instead. Agreed by the whole team in the team group on 25 December 2026; approved by the Product Owner. | `POST /api/animals/{animalId}/cancel-reservation` (#193, #195), Screen 15 (#196), `docs/06-architecture.md` (#197), `docs/01-proposal.md` (#198) |
| K36 | Open issues OI-05, OI-06 and OI-07 | Closed with the current behaviour, without code changes. OI-05: the species is free text, and BR-06 (apartment permission) applies only to dogs. OI-06: "remove" in FR-05 means archiving (soft delete); the record and its history are kept. OI-07: the only mandatory document is the apartment permission (BR-06). Agreed by the whole team in the team group on 25 December 2026; approved by the Product Owner. | `docs/01-proposal.md`, US-05, US-12 |

## Task Assignment

| Member | Role | Tasks (target date) |
|---|---|---|
| Aslınur İlay Tekin | DevOps Engineer | SonarQube Cloud in CI with backend coverage (17 Dec); MySQL service and frontend tests in CI, test reports as artifacts (19 Dec); E2E job in CI with the QA Engineer (21 Dec); demo recovery scenario and clean-clone Docker check (22 Dec) |
| Efekan Coşkun | QA Engineer | Playwright E2E suite with the main journey (18 Dec); role scenarios and error cases, all E2E tests green in CI (21 Dec); final E2E and integration test report `docs/12-final-test-report.md` and the remaining NFR measurements (23 Dec) |
| Işıl Gültekin | Lead Software Architect | List of differences between the architecture document and the code (17 Dec); final `docs/06-architecture.md` (21 Dec); backend Sonar fixes, technical debt report comments, fix for Pending applications of archived animals (22 Dec); defence evidence page and expected jury questions (24 Dec) |
| Fatma Nur Kodak | Implementation Developer | `data-testid` attributes for the E2E tests with the QA Engineer (18 Dec); frontend Sonar fixes, Firefox and Edge fixes, shelter column on Screen 9 for Admin (22 Dec) |
| İlayda Erşin | Product Owner | Check of the 15 user stories against their acceptance criteria (19 Dec); final backlog with story points, priority and traceability (22 Dec); demo story and order (24 Dec) |
| Şevval Sıla Çelik | Scrum Master | Sprint 4 issues, board and this decision log (16 Dec); peer assessment form (20 Dec); stand-up records and the Sprint 3 and Sprint 4 retrospectives (K34); final submission document draft (25 Dec); `CONTRIBUTIONS.md` Sprint 4, final release and tag `v1.0.0` (26 Dec) |

## Timeline

| Date | Milestone |
|---|---|
| 17 December | SonarQube and E2E infrastructure ready |
| 21 December | Tests and fixes complete |
| 23 December | Code freeze (afterwards only critical bug fixes) |
| 24 December | Document freeze; every member has prepared their 2 – 3 minute contribution explanation |
| 25 December | Demo and defence rehearsal (full length, with jury questions) |
| 26 December | Final tag `v1.0.0` and last check from a clean clone |
| 27 December | Teams submission (before noon) |
