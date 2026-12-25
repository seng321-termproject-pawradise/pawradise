# Live Jury Demo Scenario (Final Submission – 10 Minutes)

**File:** `docs/14-demo-scenario.md`  
**Duration:** 10 Minutes (Live Docker Compose Demo + Recovery)  
**Environment:** Single-command startup via `docker compose up --build`  

---

## Demo Flow & Role Sequence

| Time | Role | Screen(s) | Action & Business Rule Demonstrated |
| :---: | :--- | :--- | :--- |
| **0:00 – 1:00** | **DevOps (İlay)** | Terminal | Show `docker compose up --build` running cleanly with backend, frontend, and MySQL health checks (`GET /api/health` → `ok`). |
| **1:00 – 2:30** | **Shelter Owner** | Screen 2, 8, 10 | Register/login as `SHELTER_OWNER`, submit shelter profile (`POST /shelters` → `Pending`), show **Decision K2** (`403` before Admin approval). |
| **2:30 – 3:30** | **Admin** | Screen 1, 17, 18 | Login as seeded `ADMIN`, review & **Approve** the shelter (`FR-04`). Switch back to Shelter Owner → create animal listing **"Pamuk" (Dog)** via Image URL (**Screen 10**, `FR-08`). |
| **3:30 – 5:30** | **Adopter 1 & Adopter 2** | Screen 3, 4, 5 | Login as **Adopter 1**: browse & filter `Dog` (**Screen 3**), view Pamuk (**Screen 4**). Try applying with `livesInApartment = true` **without** `APARTMENT_PERMISSION` → show **`422` error (BR-06)**. Attach `APARTMENT_PERMISSION` URL → **`201 Created`**. Try submitting a second application for Pamuk → show **`409 Conflict` (K23)**. Login as **Adopter 2** → apply for Pamuk (`201`, **BR-01** multiple applicants) **and also apply for a second available animal** so Adopter 2 retains a `Pending` application for the ban step. |
| **5:30 – 7:00** | **Shelter Owner** | Screen 12, 13, 14 | View applications for Pamuk (**Screen 12–13**). **Approve Adopter 1** → Pamuk becomes `Reserved`, **Adopter 2's Pending application is automatically `Rejected` (BR-02 / FR-19)**. Show immutable timeline on **Screen 14** (`FR-21`). |
| **7:00 – 8:00** | **Shelter Owner** | Screen 9, 15 | Record physical handover for Pamuk (**Screen 15**, `FR-12`) → Pamuk becomes `Adopted` and `ownerAdopterId` is set (`BR-04`). |
| **8:00 – 9:00** | **Admin** | Screen 16 | Ban **Adopter 2** (who still has a `Pending` application on the second animal) (**Screen 16**, `FR-06`) → show **BR-07** (`Pending` application automatically becomes `Rejected`, while Adopter 1's `Approved` application remains unchanged). |
| **9:00 – 10:00** | **DevOps (İlay)** | Terminal | **Recovery Step (`docs/10-deployment-plan.md` §10.4):** Kill/stop the backend container → show automatic restart/recovery in ~3 s; run `docker compose down && docker compose up -d` (without `-v` so `mysql_data` is preserved) and verify persisted data remains intact. |
