# Sprint 4 Retrospective (Online)

| Field | Value |
|---|---|
| Sprint | Sprint 4 (quality, final documentation and release), 15 – 27 December 2026, released as `v1.0.0` |
| Format | Prepared by the Scrum Master from the Sprint 4 stand-ups, the impediment log, the decision log and the pull requests; confirmed by every member through an approval on the pull request that adds this file |
| Date | 27 December 2026 |
| Facilitated and recorded by | Şevval Sıla Çelik (Scrum Master), decision K34 |
| Participants | İlayda Erşin, Şevval Sıla Çelik, Işıl Gültekin, Efekan Coşkun, Aslınur İlay Tekin, Fatma Nur Kodak |

Sources: [`sprint-4-standups.md`](sprint-4-standups.md), [`impediment-log.md`](impediment-log.md), [`sprint-4-decision-log.md`](sprint-4-decision-log.md), [`sprint-3-retrospective.md`](sprint-3-retrospective.md) (actions A1 – A8) and [`peer-assessment.md`](peer-assessment.md).

## 1. What went well

- The Sprint 3 actions A1 – A8 were applied: pull requests were smaller, opened from `develop`, reviewed and merged faster, and merged in an agreed order (K24, K33).
- CI now checks much more automatically: SonarQube Cloud with backend and frontend coverage, the MySQL integration tests, the frontend tests and the Playwright end-to-end tests (K26 – K28). On 26 December all jobs passed: 684 backend tests, 267 frontend tests and 6 browser scenarios.
- QA covered the final release from several sides: browser compatibility (55/55 runs, including Firefox and Edge), performance checks, deployment portability and the NFR-04 usability test (5/5 on every task).
- The architecture document was aligned with the implemented code (v2.0) and updated for K35 (v2.1) and K36 (v2.2, #214); the backlog is traceable from story to pull request, test and screen, and all 15 stories were checked against their acceptance criteria.
- The Docker images were hardened and recovery, backup and restore were documented.
- When a gap in the adoption flow was found (OI-01, a reservation could not be cancelled), the team agreed decision K35 in one day, kept it small, delivered backend, contract, tests, frontend and documents within the agreed deadline, and recorded it as the only exception to the code freeze.
- Process records were kept during the sprint: stand-ups at the milestones, an impediment log, the Sprint 3 retrospective with input from every member, and a peer assessment confirmed by every member.

## 2. What was difficult / what should improve

- Open issues in the requirements (OI-01, OI-05 – OI-07) were closed only at the end of the project (K35, K36); they should be decided as soon as they are found.
- The SonarQube quality gate blocked frontend pull requests for two days until frontend coverage was sent to Sonar (I-07).
- Some fixes and final checks still moved to the last days before the submission, after the code freeze.
- The date and length of the demo were not known until the last days (I-08), so the rehearsal could not be timed exactly.
- The GitHub two-factor authentication requirement changed how members push; some members had to set up new credentials (I-06).

## 3. What we would do differently in the next project

| # | Action | Owner |
|---|---|---|
| B1 | Decide every open issue in the requirements in the sprint in which it is found, and record it in the decision log. | Product Owner, Scrum Master |
| B2 | Set up static analysis, frontend coverage and end-to-end tests in CI from the first sprint, not in the last one. | DevOps Engineer, QA Engineer |
| B3 | Plan a buffer of at least two days between the code freeze and the submission, and keep the final checks (clean clone, demo scenario) inside that buffer. | Scrum Master |
| B4 | Keep stand-up and retrospective records from the first sprint. | Scrum Master |
| B5 | Rehearse the demo scenario against the released build, step by step, before the document freeze. | Product Owner, all members |
