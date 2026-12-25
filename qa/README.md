# Final QA checks

## NFR-10 · clean deployment

Use Docker Compose 2.24.4 or later and Python 3.12. Run `python qa/portability.py` from the repository root. The Linux workflow runs this command on Ubuntu. For Windows use Docker Desktop with Linux containers. Check the workflow logs and keep the Windows console output.

Each attempt uses a random Compose project, a new MySQL volume and generated credentials. The test overrides published ports only, keeping Nginx on an ephemeral loopback port. It runs `docker compose up --build -d --wait`, displays service status, checks the SPA root and proxied health response, signs in as the seeded admin and requires an empty authenticated animal list. Each attempt removes its own project, images and volume. Docker layer caching is allowed. Do not point this script at a modified Compose file using external or shared volumes.

**Acceptance** requires three successful attempts on each OS. The Windows 10 build 19045 run with Docker Desktop and Compose 5.8.1 passed [three attempts](windows-summary.txt) on the application at 28ceb13. The [Ubuntu Docker Engine run](https://github.com/seng321-termproject-pawradise/pawradise/actions/runs/50513413312/job/155862508655) with Compose 5.1.3 passed three attempts on 19 December 2026. Combined result **6/6**.

## NFR-04 · confirmation and cancellation

After the [browser setup](../e2e/README.md), run `npm test -- confirmation.spec.js` from e2e. The test checks withdrawal, approval, rejection, archive and ban dialogs. It compares persisted animal, application and user data before and after cancellation and fails on any mutation request. Approval and ban must explain automatic rejection. The five cancellation checks passed in local Chromium on Windows. A separate Windows run combined the test at af67e83 with the suite at fe873fa (#165). All six scenarios passed in each of 11 browser configurations, [66/66 total](combined-junit.xml). This is pre-merge evidence. Repeat the suite on the final release candidate.

## NFR-04 · moderated usability protocol

Recruit five representative users. Use anonymous codes P1 through P5 and a clean synthetic dataset for each user. Explain that the product is being tested. Record the screen only with explicit consent. Do not record credentials or personal details. Reset the starting state before each task. Stop the timer when the user finishes or abandons the task. Record any hint as assistance. Time is descriptive only.

| ID | Moderator prepares | Read aloud, without UI hints | Verify |
| --- | --- | --- | --- |
| A | Logged out, unused synthetic email and password | Create an adopter account and sign in. | Adopter session opens. |
| B | Signed-in adopter, available cat named Luna, house | Apply to adopt Luna. You live in a house. | One Pending application for Luna. |
| C | Approved owner, eligible Pending application for a second animal | Accept the adoption request for this animal. | Approved application and Reserved animal. |
| D | New owner without a shelter, synthetic details card | Submit your shelter for registration review using the details provided. | Shelter status Pending. |

**Dataset for each participant.** Run these commands on a disposable test stack only: `docker compose down -v` deletes the `mysql_data` volume and every record in it, so never use it on a stack whose data must be kept. Then start the stack and create the synthetic data with `qa/usability_setup.py`. The script uses only the public API, refuses to run if the database already contains animals, and prints the moderator card for tasks A–D. It signs in as the Admin with `ADMIN_EMAIL` and `ADMIN_PASSWORD`; pass the same values that Docker Compose reads from `.env`.

```powershell
docker compose down -v
docker compose up --build -d --wait
$env:ADMIN_EMAIL = "<ADMIN_EMAIL from .env>"
$env:ADMIN_PASSWORD = "<ADMIN_PASSWORD from .env>"
python qa/usability_setup.py
```

On Linux or macOS: `ADMIN_EMAIL=... ADMIN_PASSWORD=... python3 qa/usability_setup.py`. `PAWRADISE_URL` (default `http://localhost`) points the script at another address.

Use [the worksheet](participants.csv). Enter yes or no for completion, assistance and abandonment. Record errors and elapsed seconds separately. A success requires correct completion without assistance or abandonment. Score each task independently. At least four of five users must succeed on **each** task. Never average across tasks. Keep navigation and visual inspection against the approved designs separate from participant scoring.

**Participant status** — executed on 24 Dec 2026 by Işıl Gültekin (moderator) with five participants (P1–P5) from outside the team who had not used Pawradise before. The stack was reset with `docker compose down -v` and `qa/usability_setup.py` before each participant. Never count automated runs as participants.

| Task | Successes (target ≥ 4/5) | Median time | Range | Result |
| --- | --- | --- | --- | --- |
| A · create an adopter account and sign in | 5/5 | 51 s | 40–67 s | Pass |
| B · apply to adopt Luna (house) | 5/5 | 37 s | 20–45 s | Pass |
| C · accept the adoption request | 5/5 | 10 s | 8–17 s | Pass |
| D · submit the shelter for review | 5/5 | 52 s | 40–60 s | Pass |

All tasks met the 4/5 target; no participant needed assistance or abandoned a task, and no errors were recorded. In task B no participant uploaded a document (none is required for a cat and a house) and three of five wrote an optional note. Task A time is sign-up plus sign-in. Raw results: [participants.csv](participants.csv).
