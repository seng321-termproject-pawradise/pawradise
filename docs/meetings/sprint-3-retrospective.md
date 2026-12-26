# Sprint 3 Retrospective (Online)

| Field | Value |
|---|---|
| Sprint | Sprint 3 (MVP, CI and unit-test coverage), released as `sprint-3` on 14 December 2026 |
| Format | Asynchronous, in the team's WhatsApp group; every member answered the three questions in writing |
| Period | 20 – 23 December 2026 |
| Facilitated and recorded by | Şevval Sıla Çelik (Scrum Master), decision K34 |
| Participants | İlayda Erşin, Şevval Sıla Çelik, Işıl Gültekin, Efekan Coşkun, Aslınur İlay Tekin, Fatma Nur Kodak |

The answers below are summarised from each member's message and translated into English.

## 1. What went well

- All 15 user stories and all 18 screens were delivered and released on time; the primary user journey works from the user interface.
- Backend and QA coordination worked well; strong backend tests (661 tests, 98 % coverage). The MySQL concurrency tests found a real deadlock and a stale BR-08 count before the release, which led to K20 and K21.
- The OpenAPI contract let frontend and backend work in parallel; shared modules (`errors.py`, `deps.py`, `tests/factories.py`, the API client and the error components) kept the code consistent.
- Docker Compose starts the whole system with one command; health checks start the services in the right order.
- Git-Flow, issue references and the review rule (K14, K17) worked; branch protection and required CI checks kept `develop` green.
- Decisions (K10 – K25) were recorded in pull requests, so the reason for each choice is in the repository. Late decisions such as K25 were still closed on the same day.
- Reviews were fast at the end, the final end-to-end test caught #145 and #153 before submission, and the team submitted calmly a day early.

## 2. What was difficult / what should improve

- Approved pull requests were not merged between 6 and 12 December; while they waited, they conflicted with each other.
- Dependent branches, stacked pull requests and shared files such as `App.jsx` caused repeated conflicts, and setting up the test environments took time; merge order was not agreed in advance, and one screen was briefly broken (#139 / #128).
- Frontend pull requests waited for their backend endpoints (#128, #130) and for shared CSS and authentication (#92, #79, #126), so ready screens could not be merged and some screens needed Figma/CSS rework.
- Some decisions (K22, K25) were made late in the sprint, close to the code freeze.
- CI ran only part of the tests: MySQL, frontend and end-to-end tests and code quality were not checked automatically.
- Backlog traceability links (issue → PR → test → screen) were updated in bulk at the end instead of continuously.
- No stand-up or retrospective records were kept during the sprint, and much of the work moved to the last days and late hours.

## 3. What we will do differently in Sprint 4

| # | Action | Owner | Status (23 December) |
|---|---|---|---|
| A1 | Agree the merge order in advance; merge pull requests that touch shared files one after another (K24, K33). | Lead Software Architect | Applied |
| A2 | Open pull requests from `develop`, keep them small, and do not stack them; communicate earlier on shared tasks and develop test automation in parallel with the features. | All members | Applied |
| A3 | Merge an approved pull request on the same day; review on the day it is opened. Prioritise backend endpoint and shared-component pull requests that other work depends on. | All members | Applied |
| A4 | CI runs MySQL, frontend and end-to-end tests and SonarQube Cloud (K26 – K28); no merge unless CI is green. Send frontend coverage to Sonar as well. | DevOps Engineer | Applied (#170); frontend coverage in #188 |
| A5 | Agree decisions at the start of the sprint and finish work before the code freeze (23 December); keep the last days for rehearsal and fixes (K32). | Scrum Master, Product Owner | Applied |
| A6 | Update backlog traceability when a pull request is opened. | Product Owner | Applied (#158) |
| A7 | Record stand-ups at the milestones, keep an impediment log and hold a Sprint 4 retrospective (K34). | Scrum Master | Applied (`sprint-4-standups.md`, `impediment-log.md`) |
| A8 | Check the Docker setup from a clean clone before submission. | DevOps Engineer | Applied (#175) |
