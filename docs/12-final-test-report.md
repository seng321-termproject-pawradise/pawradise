# Final E2E and integration test report

**19 December 2026 · Sprint 4 · Efekan Coşkun · [#161](https://github.com/seng321-termproject-pawradise/pawradise/issues/161)**

## CI results for 26 December 2026

All five jobs passed in [CI run 52004417350](https://github.com/seng321-termproject-pawradise/pawradise/actions/runs/52004417350) on `develop` at [451c142](https://github.com/seng321-termproject-pawradise/pawradise/commit/451c142d78219fedf4f7a636d5c9f2e409eba4b1).

| Suite | Passed | Scope |
| --- | ---: | --- |
| [Backend pytest](https://github.com/seng321-termproject-pawradise/pawradise/actions/runs/52004417350/job/160791979642) | 344 | The default job skipped the 340 MySQL tests. |
| [MySQL integration](https://github.com/seng321-termproject-pawradise/pawradise/actions/runs/52004417350/job/160791979675) | 340 | The dedicated job ran all 340 skipped tests. |
| **Backend total** | **684** | 344 + 340, each test counted once. |
| [Frontend node:test](https://github.com/seng321-termproject-pawradise/pawradise/actions/runs/52004417350/job/160791979425) | 267 | 35 suites, zero failures or skips. |
| [Playwright](https://github.com/seng321-termproject-pawradise/pawradise/actions/runs/52004417350/job/160791979759) | 6 | Chromium, including the BR-07 ban and unban scenario. |

The six browser scenarios did not exercise **Cancel reservation** on Screen 15 (K35). Verify that flow separately during the clean-clone Docker Compose demo. The local browser matrix and performance measurements below apply to the original revisions.

## Original results for 19 December 2026

All five browser scenarios passed in CI and in 55 local browser and viewport runs. All 180 page loads met the three-second limit. Both API query types met the latency and error targets in isolation. Unfiltered latency exceeded the target during concurrent QA workloads. Safari remains untested.

The application under test was [28ceb13](https://github.com/seng321-termproject-pawradise/pawradise/commit/28ceb13667140f01ae6aea815a71c39b66d32048), the merge of #162 into develop. The [test suite at fe873fa](https://github.com/seng321-termproject-pawradise/pawradise/tree/fe873fafa6c51b2b9893a0b68d65f16a389b548d/e2e) in [#165](https://github.com/seng321-termproject-pawradise/pawradise/pull/165) changes only E2E files and CI. Results apply to those revisions. Recheck affected flows if the release candidate changes.

## Integration and CI on 19 December

| Suite | Result | Scope |
| --- | ---: | --- |
| Backend pytest | 661 passed | 98.01% statement coverage, 2 warnings, no skips |
| MySQL subset of pytest | 340 passed | 60 shelter administration, 40 user administration, 200 approval and quota races, 40 ban versus approval |
| Frontend node:test | 247 passed | 31 suites, no failures or skips |
| Playwright in CI | 5 passed | Chromium, Linux, SQLite, no failures, errors or skips |

[GitHub Actions run 50510615822](https://github.com/seng321-termproject-pawradise/pawradise/actions/runs/50510615822) passed all three jobs. The [HTML and JUnit artifact](https://github.com/seng321-termproject-pawradise/pawradise/actions/runs/50510615822/artifacts/17318851611) has a 14-day retention period. The local pytest run used the three dedicated MySQL databases described in [Sprint 3 QA](11-sprint-3-qa.md). The CI backend job uses SQLite and does not reproduce MySQL locking.

## End-to-end checks

Each scenario uses synthetic accounts and the real FastAPI routes. The browser suite builds the SPA and starts a separate SQLite server. The Docker performance run uses Nginx and MySQL.

| Scenario | Observed checks |
| --- | --- |
| Adoption | Owner registration, shelter approval by an admin, dog publication, adopter registration, listing, application and approval. Available → Reserved → Adopted persisted after handover. A second handover was unavailable. |
| Roles | An adopter reached the 403 page on two owner routes and the admin user list. Logout blocked access to personal applications. |
| BR-06 | The dog application form required apartment permission. After a document URL was supplied, submission and approval succeeded. Backend tests also checked HTTP 422 without permission. |
| K23 | A duplicate pending submission returned HTTP 409 and displayed the conflict. Withdrawal and rejection each allowed a fresh submission. |
| BR-07 | Banning rejected the pending application and blocked login. Unbanning restored login and left the application rejected. |

## NFR-06 and NFR-07 browser compatibility and layout

**55/55 passed** in the [final Windows run](evidence/final-qa/junit.xml). Each cell counts five end-to-end scenarios. A dash means that the configuration was outside this E2E run.

| Browser or engine | 360 × 800 | 768 × 1024 | 1440 × 900 |
| --- | ---: | ---: | ---: |
| Chromium 160.0.8195.19 | 5/5 | 5/5 | 5/5 |
| Firefox 162.0 (Playwright build) | 5/5 | 5/5 | 5/5 |
| WebKit 27.2 | 5/5 | 5/5 | 5/5 |
| Google Chrome 159.0.8154.58 | — | — | 5/5 |
| Microsoft Edge 159.0.4402.55 | — | — | 5/5 |

The first matrix run passed 46/55. Nine WebKit scenarios failed at login after registration. The helper now waits for the sign-in form, checks the prefilled email and types the password into the login field. The full rerun passed without retries. Only the test helper changed.

A separate layout run used 13 checks per browser and viewport, including invalid login, access control, withdrawal, application review, handover, status history, animal editing and archiving, and admin dialogs. **195/195 passed** across five browsers or engines and three sizes. None of the 285 [document-width checks](evidence/final-qa/layout.csv) at 19 checkpoints per configuration exceeded the viewport. Wide tables may scroll internally. Sample [application form](evidence/final-qa/chrome-360-apply.png), [Screen 12](evidence/final-qa/chrome-360-screen12.png) and [handover dialog](evidence/final-qa/chrome-360-handover.png) screenshots show Chrome at 360 px.

These checks cover selected states. They do not certify every screen for clipping or overlap. Safari on macOS was unavailable and is recorded as **not executed**. WebKit is an additional engine check.

## NFR-01 performance

### Page readiness

Playwright Chromium, 1440 × 900, local Docker Compose, no network throttling. Each page used a new browser context with the appropriate role and 30 navigations in that context. Timing ran from navigation start through a Playwright trial click on the main action, including its visibility and actionability checks. No external photos were loaded. All **180/180** loads met the 3,000 ms limit.

| Page | Action checked | p95 (ms) | Maximum (ms) |
| --- | --- | ---: | ---: |
| Login | Sign in | 78 | 1,465 |
| Animal list | First detail link | 366 | 378 |
| Animal detail | Apply | 92 | 94 |
| My applications | View details | 90 | 123 |
| Application review | Approve | 95 | 144 |
| User management | Ban | 95 | 499 |

The p95 column uses the 29th sorted observation of 30. [Raw page samples](evidence/final-qa/pages.json).

### Authenticated animal listing

The [verification plan](08-nfr.md) requires p95 below 1,000 ms and fewer than 1% errors for each query. A clean Compose database contained 1,000 available animals, alternating dogs and cats with age in years equal to the zero-based record index modulo 10. Records used no images. The two queries returned 1,000 and 200 rows respectively.

k6 ran inside the Compose network against Nginx using an adopter token acquired outside the timing loop. Twenty virtual users alternated the two GET requests, waiting one second after each response. A 60-second warm-up preceded a separate 300-second measurement. No client cache was used. Database and OS caches remained warm. Checks validated HTTP 200, array length, ID, name, status and filter matching. Durations exclude login. Sizes below are uncompressed ASCII JSON bodies.

| Query | Requests | Body (bytes) | p95 | Errors | Isolated result |
| --- | ---: | ---: | ---: | ---: | --- |
| /api/animals | 2,860 | 249,894 | 171.47 ms | 0 | Pass |
| /api/animals?species=Dog&minAge=2&maxAge=5 | 2,859 | 49,979 | 64.37 ms | 0 | Pass |

[Isolated k6 summary](evidence/final-qa/k6-isolated.txt) · [Concurrent QA run](evidence/final-qa/k6-concurrent.txt)

During the first five-minute run, other browser and database suites shared the host. Unfiltered p95 reached **1.82 s** (1,947 requests, failed latency target) and filtered p95 reached 618.26 ms (1,948 requests). Neither query had errors. After the other suites finished, we repeated the warm-up and measurement without changing the application or dataset. The table shows that isolated run. The difference warrants a dedicated capacity check before combining performance and integration jobs on a shared runner.

## Reproduction and environment

- Windows 10 Pro 10.0.19045, Intel Core i7-12650H, 16 GB RAM. Docker Engine 29.10.1, Compose 5.8.1, 16 logical CPUs and 7.59 GiB available to Docker.
- MySQL 8.0.46, Python 3.12.16 in the backend container, Nginx 1.27.5, k6 2.4.0, Playwright 1.66.0. Local Node.js 26.13.1 and Python 3.12.10. CI uses Node.js 22 and Python 3.12.
- For pytest, set QA14_MYSQL_URL, QA93_MYSQL_URL and QA95_MYSQL_URL only to the dedicated test databases. From backend run `python -m pytest -q --cov=app --cov-fail-under=50`. From frontend run `node --test "src/**/*.test.js"`.
- Follow the [pinned E2E setup](https://github.com/seng321-termproject-pawradise/pawradise/blob/fe873fafa6c51b2b9893a0b68d65f16a389b548d/e2e/README.md). In PowerShell set `$env:E2E_MATRIX='1'` and run `npm test -- --workers=2` in e2e for the compatibility matrix. Use a clean environment for the default CI run.
- The tested frontend exposed no data-testid attributes. The tests use form identifiers and accessible controls. Revisit selectors once stable test IDs are available.
