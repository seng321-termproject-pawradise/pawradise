# Sprint 3 QA plan and results

On 13 December 2026, all 621 backend tests and 187 frontend tests passed on
[develop at ddaa2a2](https://github.com/seng321-termproject-pawradise/pawradise/commit/ddaa2a2291034659217792fd698c1e0b78dbccd4).
The mobile layout failed the NFR-07 width check. End-to-end adoption remains
blocked at the listing, submission and review screens on this revision.

## Automated checks

| Check | Expected | Result |
|---|---|---|
| Backend tests | All collected cases pass with the three QA databases enabled | 621 passed, including 340 MySQL cases. Zero skipped. |
| Application statement coverage | At least 50% under the [Sprint 3 decision](meetings/sprint-3-decision-log.md) | 1,144 of 1,169 statements covered (97.86%) |
| Frontend Node tests | Session, route access, redirects, registration and animal detail checks pass | 187 passed in 23 suites, zero skipped |
| Static checks and production build | Ruff, ESLint and Vite exit successfully | Passed |
| [GitHub Actions run 97](https://github.com/seng321-termproject-pawradise/pawradise/actions/runs/49122977170) | Backend and frontend jobs pass | Passed. The local run also enabled the opt-in MySQL and Node tests. |

### MySQL scenarios

All cases below passed. The synchronized workers call services with independent
database sessions. The codes in this table describe service outcomes. API tests
exercise HTTP separately.

| Scenario and input | Expected and observed outcome | Runs |
|---|---|---:|
| [NFR-08](../backend/tests/test_approval_quota_mysql.py) · 20 adopters seek the same available animal | One success, 19 conflicts (409), one reservation, 19 rejected applications, one animal history row and 20 application history rows | 100 |
| [BR-08](../backend/tests/test_approval_quota_mysql.py) · two animals already count toward one adopter's quota, two concurrent approvals | One success and one 422. Three animals count toward the quota and one application remains pending. | 100 |
| [US-03](../backend/tests/test_admin_shelter_mysql.py) · approve/reject, approve/approve and reject/reject | One decision succeeds and the competing operation returns 409. The winning decision persists. | 60 |
| [US-04](../backend/tests/test_admin_user_mysql.py) · two concurrent bans or two unbans | One success and one 409 with consistent user and application state | 40 |
| [US-04 × US-14](../backend/tests/test_ban_approval_mysql.py) · force both operation orders | Ban first rejects the pending application and approval returns 409. Approval first preserves the reservation through the ban. History identifies the acting user. | 40 |

## Browser checks

The production frontend build was served on loopback alongside the FastAPI
routes. Each run used a fresh SQLite database with synthetic accounts for
an adopter, an approved shelter owner and an admin. Fixtures supplied one
pending application and one approved application for a reserved animal.
Direct links reached the implemented pages where navigation was incomplete.

Each of the four browser environments ran 12 functional checks at each of
three viewport sizes. All 144 executions met the expectations below.
Page width was measured separately at ten checkpoints per run.

| Case | Steps and expected result |
|---|---|
| UI-01 | Register an adopter. Expect 201 and return to login with the email prefilled. |
| UI-02 | Visit My Applications while signed out. Expect login. |
| UI-03 | Submit an incorrect password. Expect a visible login error. |
| UI-04 | Log in as the adopter. Expect the requested application list and detail link. |
| UI-05 | Withdraw the pending application. Expect 200, Withdrawn after reload and no second withdraw action. |
| UI-06 | Open an available animal and select Apply to adopt. Verify the link reaches the form route. The screen has only a heading on this revision. Submission is blocked. |
| UI-07 | Open admin users as an adopter. Expect the 403 page. |
| UI-08 | Log out and revisit a protected page. Expect login. |
| UI-09 | Sign in as a shelter owner. Expect the shelter profile route and a 403 page on admin users. |
| UI-10 | Confirm physical handover of the reserved animal. Expect 200, Adopted and one matching transition in the seeded animal's history. |
| UI-11 | Create, rename and archive a listing. Expect 201, the saved new name and Archived. |
| UI-12 | Sign in as admin. Expect the shelter requests route and a 403 page on the adopter's application list. |

### NFR-06 and NFR-07

The table counts **pages wider than the viewport** out of ten checkpoints.
The acceptance target is zero. A full-page capture shows the [mobile failure](evidence/sprint-3-mobile-applications.png).

| Browser on Windows | 360 × 800 | 768 × 1024 | 1440 × 900 |
|---|---:|---:|---:|
| Chrome 159.0.8154.58 | 8 | 0 | 0 |
| Edge 159.0.4402.55 | 8 | 0 | 0 |
| Playwright Firefox 162.0 | 8 | 0 | 0 |
| Playwright WebKit 27.2 | 7 | 0 | 0 |

At 360 px, My Applications required 658–669 px. The withdrawal confirmation,
animal detail, application form route, handover, history and edit listing pages
also overflowed in all four environments. Create listing overflowed in Chrome,
Edge and Firefox. Registration and login fit all measured widths.
See [defect #145](https://github.com/seng321-termproject-pawradise/pawradise/issues/145).
These checks measured document width and exercised controls. A full visual
inspection of every screen is pending. Safari on macOS was unavailable.

## Release retest plan

| Trigger | Action and acceptance criterion |
|---|---|
| Mobile fix for #145 | Repeat the three sizes and four browser environments. Verify navigation, table actions and confirmation dialogs remain usable without page-level horizontal scrolling. |
| Listing and submission integrated (#128, #136, #130, #138) | As an adopter, filter available animals, open a listing and submit a valid application. Verify Pending in My Applications and validate missing document errors. |
| Shelter management and review integrated (#92, #139, #144, #119) | As an approved owner, review competing applications. Check rejection, single approval, reservation, physical handover and the resulting history from the UI. |
| Admin screens integrated (#110, #117) | Review a shelter registration, ban an adopter with pending applications, verify the automatic rejections, then unban and confirm those applications stay rejected. |
| Release candidate | Record its SHA and rerun the suites, CI and blocked flows. Track the remaining [NFR checks](08-nfr.md), including performance, usability and deployment portability, separately. |

## Reproduction

The local host ran Windows 10 build 19045, 16 logical processors, about 16 GB
of RAM, Python 3.12.10, Node 26.13.1 and Docker CLI 29.10.1. The MySQL fixtures
used dedicated local databases. Set the URLs through the environment with
test-only credentials before running pytest. Never point fixtures at shared
application data.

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

For browser retests, use the accounts and fixtures described above and follow
UI-01 through UI-12 on a fresh database per viewport. Compare
`document.documentElement.scrollWidth` with `window.innerWidth` after each
page has loaded. Record any page-level overflow and the affected controls.
