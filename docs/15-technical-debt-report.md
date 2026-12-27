# Static Analysis and Technical Debt Report (`docs/15-technical-debt-report.md`)

**Tool:** SonarQube Cloud (project `seng321-termproject-pawradise_pawradise`, branch `develop`)  
**Prepared by:** Işıl Gültekin (Lead Software Architect), with input from Aslınur İlay Tekin (DevOps Engineer) and Fatma Nur Kodak (Implementation Developer)  
**Date:** December 27, 2026  
**Decision:** K26 (static analysis in CI; findings are fixed or justified; a technical debt report is added)

---

## 1. Scope and Method

| Item | Value |
|---|---|
| Analysis | The `sonar` job in `.github/workflows/ci.yml` runs on every pull request and on every push to `develop`, after the backend and frontend jobs. |
| Analysed sources | `backend/app`, `frontend/src`, both Dockerfiles, `frontend/nginx.conf`, `docker-compose.yml`, `.github/workflows` (`sonar-project.properties`) |
| Tests | `backend/tests`, `frontend/src/**/*.test.js`, `e2e/` are analysed as test code, not as sources. |
| Coverage input | Backend: `backend/coverage.xml` (pytest). Frontend: `frontend/coverage/lcov.info` (node:test, #188, #189). |
| Coverage exclusion | `frontend/src/**/*.jsx`: the React screens are covered by the Playwright end-to-end tests (`e2e/`), which do not produce line coverage. The logic they use (`.js` modules) is covered by unit tests. |
| Quality gate (new code) | Coverage ≥ 80.0 %, duplicated lines ≤ 3.0 %. A pull request is not merged unless the gate and all other CI jobs pass. |

Terms used by SonarQube:

- **Reliability:** findings that can cause wrong behaviour (bugs).
- **Security:** vulnerabilities, and security hotspots that need a manual review.
- **Maintainability:** code smells. Their estimated fixing time is the **technical debt**; the **debt ratio** is that time divided by the estimated time to write the code.

## 2. Results on `develop`

Final analysis: commit `d190a22` (merge of #208), 27 December 2026. It includes the fixes in Section 3.2 (#203 and #205). The "before" column is the analysis of commit `8f5e804` (merge of #196), 26 December 2026.

| Measure | Before (`8f5e804`) | Final (`d190a22`) | Final rating |
|---|---|---|---|
| Quality gate | Passed | Passed | – |
| Reliability | 9 open findings (C) | 0 open findings | A |
| Security | 0 vulnerabilities, 0 security hotspots | 0 vulnerabilities, 0 security hotspots | A |
| Technical debt (maintainability) | 0 min, 0 code smells | 0 min, debt ratio 0.0 %, 0 code smells | A |
| Lines of code | 8,989 | 8,989 | – |
| Coverage (overall / new code) | 91.9 % / 98.1 % | 91.9 % / 98.1 % | – |
| Duplicated lines (overall / new code) | 4.6 % / 0.0 % | 4.6 % / 0.2 % | – |
| Accepted findings | 5 | 5 (Section 3.3) | – |

## 3. Findings and How They Were Resolved

### 3.1 Fixed earlier in Sprint 4

| Area | Finding | Fix | Pull request |
|---|---|---|---|
| CI workflow | Database password written in the workflow file | The disposable MySQL test service in CI runs with an empty password (`MYSQL_ALLOW_EMPTY_PASSWORD`), so no password is stored in the file | #169 |
| CI workflow | Third-party action referenced by a movable tag | `SonarSource/sonarqube-scan-action` pinned to a commit SHA | #169 |
| CI workflow / Dockerfile | Package installation could run setup scripts | `pip install --only-binary :all:` (prebuilt wheels only) | #169 |
| Containers | Containers ran as root | Backend runs as `appuser`; frontend uses `nginx-unprivileged` on port 8080 | #175 |
| Frontend | Session id could fall back to `Math.random` (weak randomness) | Session id is created only with Web Crypto (`getRandomValues`) | #184 |
| Frontend | E-mail regular expression could backtrack on long input (ReDoS) | Pattern without overlapping character classes, in `LoginPage.jsx` and `registerForm.js`; a timing test for long input was added | #184 |

### 3.2 The last 9 open findings, now closed

| Rule | Where | What Sonar reported | Assessment | Resolution |
|---|---|---|---|---|
| `javascript:S9383` (8×) | `Handover.jsx`, `ApplicationManagement.jsx`, `ApplicationReview.jsx`, `AnimalStatusHistory.jsx`, `ShelterProfile.jsx`, `EditAnimalPage.jsx`, `ApplicationDetail.jsx`, `MyApplications.jsx` | A promise returned by the load function in `useEffect` is neither awaited nor handled. | No real defect: every load function catches its own errors and shows them on the screen. The call is intentionally not awaited, because an effect cannot be `async`. | Marked explicitly with `void`, for example `void load()`; behaviour unchanged (#205) |
| `python:S5863` (1×) | `backend/tests/test_security.py` | The assertion compares an expression with itself. | False positive: the test checks that hashing the same password twice gives two different bcrypt hashes (random salt), so the two calls do not return the same value. | The two hashes are stored in separate variables; the test now also checks that both hashes verify (#203) |

### 3.3 Accepted findings (5)

| Rule | Where | What Sonar reports | Justification |
|---|---|---|---|
| `S8544` (5×) | `backend/Dockerfile:8`; `.github/workflows/ci.yml` lines 42, 43, 128, 129 | Dependencies are installed without a lock file for the resolved versions. | All direct dependencies are pinned with `==` in `backend/requirements.txt`, and only prebuilt wheels are installed (`--only-binary :all:`). A lock file for the Docker image and these CI jobs was not added for this release. Accepted in SonarQube Cloud by the DevOps Engineer on 19 December 2026, with this reason recorded on each finding. |

## 4. Remaining Technical Debt

SonarQube reports no maintainability debt. The following items are known and accepted for this release. Pagination, JWT and Safari are also discussed in `docs/06-architecture.md`, Section 12.

| Item | Impact | Possible fix |
|---|---|---|
| Transitive Python dependencies are not locked in the Docker image and in the CI jobs of Section 3.3. The end-to-end CI job already uses a locked list with hashes (`e2e/requirements-ci.txt`). | A new image build could install a newer version of an indirect dependency. | Generate a lock file for the backend image and install from it with `--require-hashes`. |
| No pagination on `GET /animals` | 1,000 animals: p95 171 ms alone, 1.82 s while other test suites shared the host. | `limit`/`offset` parameters and paging on Screen 3. |
| JWT is only deleted in the browser on logout | A copied token stays valid for at most 30 minutes; a ban takes effect immediately. | Server-side token revocation list. |
| React screens (`.jsx`) have no line coverage | Coverage of the screens is shown by the end-to-end tests, not by a percentage. | Component tests with a DOM test library. |
| Safari not tested | Checked with WebKit in Playwright only. | Manual test on macOS Safari. |

## 5. How to Check the Results

1. Open the project in SonarQube Cloud and select the branch `develop`.
2. **Summary:** quality gate, new code and overall code measures.
3. **Issues:** open findings; filter *Issue status → Accepted* to see the accepted findings and their reasons.
4. Each pull request also gets a SonarQube Cloud comment with its quality gate result.
