# Sprint 3 QA plan and results

The release candidate is
[develop at 59e481c](https://github.com/seng321-termproject-pawradise/pawradise/commit/59e481c),
after #136, #138 and the #145 fix were merged. On 13 December 2026, all 661
backend tests and 247 frontend tests passed on it, including every MySQL
concurrency scenario. The end-to-end adoption flow now works from the UI:
listing, application, shelter review, approval, handover and history. The
admin screens also passed. At 360 px, one page still overflows: the Handover
card with longer animal names ([#153](https://github.com/seng321-termproject-pawradise/pawradise/issues/153)).

## Automated checks

| Check | Expected | Result on 59e481c |
|---|---|---|
| Backend tests | All collected cases pass with the three QA databases enabled | 661 passed, including 341 MySQL cases. Zero skipped. |
| Application statement coverage | At least 50% under the [Sprint 3 decision](meetings/sprint-3-decision-log.md) | 1,232 of 1,257 statements covered (98.01%) |
| Frontend Node tests | Session, routing, forms, listing, application and management checks pass | 247 passed in 31 suites, zero skipped |
| Static checks and production build | Ruff, ESLint and Vite exit successfully | Passed |
| [GitHub Actions run 123](https://github.com/seng321-termproject-pawradise/pawradise/actions/runs/49150593416) | Backend and frontend jobs pass | Passed. The local run also enabled the opt-in MySQL tests. |

### MySQL scenarios

All cases below passed again on the release candidate. The synchronized workers
call services with independent database sessions. The codes in this table
describe service outcomes. API tests exercise HTTP separately.

| Scenario and input | Expected and observed outcome | Runs |
|---|---|---:|
| [NFR-08](../backend/tests/test_approval_quota_mysql.py) · 20 adopters seek the same available animal | One success, 19 conflicts (409), one reservation, 19 rejected applications, one animal history row and 20 application history rows | 100 |
| [BR-08](../backend/tests/test_approval_quota_mysql.py) · two animals already count toward one adopter's quota, two concurrent approvals | One success and one 422. Three animals count toward the quota and one application remains pending. | 100 |
| [US-03](../backend/tests/test_admin_shelter_mysql.py) · approve/reject, approve/approve and reject/reject | One decision succeeds and the competing operation returns 409. The winning decision persists. | 60 |
| [US-04](../backend/tests/test_admin_user_mysql.py) · two concurrent bans or two unbans | One success and one 409 with consistent user and application state | 40 |
| [US-04 × US-14](../backend/tests/test_ban_approval_mysql.py) · force both operation orders | Ban first rejects the pending application and approval returns 409. Approval first preserves the reservation through the ban. History identifies the acting user. | 40 |

## Browser checks

The production frontend build was served with `vite preview` next to the
FastAPI backend. Each run started from an empty SQLite database with only the
seeded admin. All accounts, the shelter, listings and the main application
were created through the UI. Competing applications were added through the
API so that one run covers every review outcome. Each check also confirmed the
result through the API.

Chromium ran the 13 checks below at 360 × 800, 768 × 1024 and 1440 × 900.
All 39 executions passed.

| Case | Steps and expected result | Screens |
|---|---|---|
| UI-01 | Register a shelter owner. Expect a return to login with the email prefilled. | 2, 1 |
| UI-02 | Create the shelter profile. Expect Pending. | 8 |
| UI-03 | As admin, open the request and approve it. Expect Approved. | 17, 18 |
| UI-04 | Add a dog and a cat listing, then open the edit form. Expect both in Animal Management. | 9, 10, 11 |
| UI-05 | Register an adopter. Enter min age 5 and max age 1, expect the range error. Filter by species, expect only the dog, then open its detail page. | 2, 3, 4 |
| UI-06 | Apply for the dog while living in an apartment. Submitting without the permission link shows the field error. Add it and submit. Expect Pending in My Applications and on the detail page. | 5, 6, 7 |
| UI-07 | As the owner, open the three applications and approve the first. Expect Approved, the competing application Rejected and the dog Reserved. | 12, 13 |
| UI-08 | Record the handover. Expect Adopted and history rows for Available → Reserved and Reserved → Adopted. | 15, 14 |
| UI-09 | Expect Approved for the first adopter and Rejected for the second. | 6 |
| UI-10 | As admin, ban an adopter with a pending application. Expect the ban, the automatic rejection and a refused login. Unban and expect the application to stay Rejected. | 16 |
| UI-13 | Reject one application from the review screen and withdraw another from the adopter side. Expect Rejected, the animal still Available, then Withdrawn with no second withdraw action. | 13, 7 |
| UI-11 | Expect the 403 page for an adopter and an owner on admin users and for the admin on My Applications. | Error page |
| UI-12 | Log out and revisit a protected page. Expect login. | 1 |

### NFR-06 and NFR-07

Page width was measured at 24 checkpoints per run. A checkpoint fails when
`document.documentElement.scrollWidth` exceeds `window.innerWidth`. It also
fails when a control sits outside the viewport without a scrollable container.
The acceptance target is zero failures.

| Browser | 360 × 800 | 768 × 1024 | 1440 × 900 |
|---|---:|---:|---:|
| Chromium 158.0.8127.107 (Playwright 1.63, Linux) | 1 | 0 | 0 |

The #145 fix holds. My Applications, the withdrawal dialog, animal detail,
history, edit listing and create listing now fit 360 px. Screens 3 and 5
fit with filter and form errors shown. Screens 9, 12, 16 and 17 scroll their
tables inside the table container. Ban and Unban were used from inside the
scrolled table at 360 px. See the [mobile captures](evidence/sprint-3-rc-mobile-360.png).

The remaining failure is Screen 15. A single-word animal name of about 12
characters or more pushes the status badge outside the card. This was measured
by repeating the 360 px run with longer unbroken names:

| Unbroken names in the run | Checkpoints wider than 360 px |
|---|---|
| 13 characters | Handover (407 px) |
| 17 characters | Handover (448 px) |
| 21 characters | Handover (486 px), animal detail (370 px) |
| 26–30 characters | Handover, animal detail, listing, application form, status history and shelter review (362–528 px) |

[#153](https://github.com/seng321-termproject-pawradise/pawradise/issues/153)
records the defect and a two-line CSS fix, verified on the running page.
On admin pages at 360 px, the third navigation tab is only partly visible
until the menu is scrolled. This is a cosmetic observation, not an overflow.

### Initial run at ddaa2a2

The first run used Chrome 159, Edge 159, Playwright Firefox 162 and Playwright
WebKit 27.2 on Windows 10 build 19045. At 360 px, 7–8 of 10 checkpoints
overflowed in every engine, and My Applications required 658–669 px. The
[capture](evidence/sprint-3-mobile-applications.png) led to
[#145](https://github.com/seng321-termproject-pawradise/pawradise/issues/145).
The wider sizes had no overflow.

## Release retest status

| Trigger | Result on 59e481c |
|---|---|
| Mobile fix for #145 | Fixed in Chromium at all three sizes. Handover with longer names is tracked in #153. |
| Listing and submission (#128, #136, #130, #138) | Passed. UI-05 and UI-06. |
| Shelter management and review (#92, #139, #144, #119) | Passed. UI-07, UI-08 and UI-13. |
| Admin screens (#110, #117) | Passed. UI-03 and UI-10. |
| Release candidate | 59e481c recorded. Suites, MySQL scenarios and CI rerun and passed. |

Still open:

- Repeat the browser checks in Chrome, Edge, Firefox and WebKit on Windows.
  This run used only Chromium because the other engines could not be
  downloaded on the test host.
- Retest Screen 15 at 360 px once #153 is fixed.
- Track the remaining [NFR checks](08-nfr.md) separately, including
  performance, usability and deployment portability.

## Reproduction

The release-candidate run used Ubuntu 24.04, Python 3.13.18, Node 22.23.5,
MySQL 8.0.46 and Playwright 1.63 with Chromium 158. The initial run used
Windows 10 build 19045, Python 3.12.10, Node 26.13.1 and Docker MySQL. The
MySQL fixtures need dedicated local databases. Set the URLs through the
environment with test-only credentials before running pytest. Never point
fixtures at shared application data.

| Variable | Host and port | Database |
|---|---|---|
| `QA14_MYSQL_URL` | 127.0.0.1:3309 | `pawradise_qa14` |
| `QA93_MYSQL_URL` | 127.0.0.1:3307 | `pawradise_qa93` |
| `QA95_MYSQL_URL` | 127.0.0.1:3308 | `pawradise_qa95` |

In `backend/`, install the pinned requirements and Ruff 0.17.6, then run

```sh
python -m ruff check app tests
python -m pytest -q --cov=app --cov-report=term-missing --cov-report=html --cov-fail-under=50
```

In `frontend/`, run

```sh
npm ci
node --test "src/**/*.test.js"
npm run lint
npm run build
```

For browser retests, start from an empty database with the seeded admin,
serve the build with `npx vite preview` and the backend on port 8000, and
follow UI-01 through UI-13 at each size. After each page loads, compare
`document.documentElement.scrollWidth` with `window.innerWidth`. Record any
page-level overflow and the affected controls.
