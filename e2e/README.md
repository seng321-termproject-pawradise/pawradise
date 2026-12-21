# Pawradise browser tests

Use Node.js 22 and an active Python 3.12 virtual environment. Run from the repository root.

```sh
python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
cd e2e
npm ci
npx playwright install chromium --only-shell
npm test
```

On Linux runners use `npx playwright install --with-deps chromium --only-shell`.
For a repeatability check run `npm test -- --repeat-each=3 --workers=1` from this directory.

Playwright builds the frontend and starts FastAPI at http://127.0.0.1:18765.
Keep this port free. The server creates a fresh SQLite database per run from the
ORM models and seeds only an administrator. No Docker or project .env is required.
This suite does not exercise MySQL locking, migrations or Nginx.

The adoption test uses separate browser sessions for the owner, admin and adopter.
It registers users, submits and approves a shelter, lists a dog with a local image,
submits and approves an application and verifies Available → Reserved → Adopted.
After handover it reopens animal management to check that the state persisted
and that a second handover is unavailable. Failure screenshots go to test-results/.

## Business rules and CI

The rules suite checks role redirects and logout, dog apartment permission
(BR-06), duplicate pending requests and reapplication (K23), and the effect
of a ban and unban on a pending application and login (BR-07).

CI runs Chromium on pull requests and publishes the playwright-report artifact.
Open playwright-report/index.html or parse results/junit.xml after a local run.
Use E2E_MATRIX=1 on Windows for the optional compatibility run. Install Chrome
and Edge locally and run `npx playwright install firefox webkit` first.
Chromium, Firefox and WebKit cover mobile, tablet and desktop. Installed
Chrome and Edge cover desktop. WebKit is not a Safari certification.
