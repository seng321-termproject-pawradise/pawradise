# Live Jury Demo Scenario (Final Submission – 10 Minutes)

**File:** `docs/14-demo-scenario.md`  
**Duration:** 10 Minutes (Live Docker Compose Demo + Recovery)  
**Environment:** Single-command startup via `docker compose up --build`  

---

## Demo Flow & Role Sequence

| Time | Role | Screen(s) | Action & Business Rule Demonstrated |
| :---: | :--- | :--- | :--- |
| **0:00 – 1:00** | **DevOps (İlay)** | Terminal | Show `docker compose up --build` running cleanly (`GET /api/health` → `ok`) and run the demo background data script (`PR #213`: pre-loads an Approved shelter with 4 animals, Pending shelter **Mavi Pati**, 3 Adopter accounts, a `Pending` application for the ban step, and `Reserved` animal **Karamel** for the K35 cancel step). |
| **1:00 – 2:30** | **Admin** | Screen 1, 17, 18 | Login as seeded `ADMIN`, review & **Approve** the Pending shelter **Mavi Pati** (`FR-04`, Decision K2). |
| **2:30 – 4:30** | **Adopter 1 & Adopter 2** | Screen 3, 4, 5 | Login as **Adopter 1**: browse & filter `Dog` (**Screen 3**), view an available dog (**Screen 4**). Try applying with `livesInApartment = true` **without** `APARTMENT_PERMISSION` → show **`422` error (BR-06)**. Attach `APARTMENT_PERMISSION` URL → **`201 Created`**. Try submitting a second application for the same animal → show **`409 Conflict` (K23)**. Login as **Adopter 2** → apply for the same animal (`201`, **BR-01** multiple applicants). |
| **4:30 – 6:30** | **Shelter Owner** | Screen 12, 13, 14 | View applications (**Screen 12–13**). **Approve Adopter 1** → animal becomes `Reserved`, **Adopter 2's Pending application is automatically `Rejected` (BR-02 / FR-19)**. Show immutable timeline on **Screen 14** (`FR-21`). |
| **6:30 – 8:00** | **Shelter Owner** | Screen 9, 15 | Record physical handover for the newly `Reserved` animal (**Screen 15**, `FR-12`) → animal becomes `Adopted` and `ownerAdopterId` is set (`BR-04`). Then select **Karamel** (`Reserved`) on **Screen 15** and click **Cancel reservation** (**Decision K35**) → Karamel returns to `Available`, its `Approved` application becomes `Rejected`, and both are recorded in status history. |
| **8:00 – 9:00** | **Admin** | Screen 16 | Ban **Adopter 2** (who has a pre-loaded `Pending` application) (**Screen 16**, `FR-06`) → show **BR-07** (`Pending` application automatically becomes `Rejected`, while Adopter 1's `Approved` application remains unchanged). |
| **9:00 – 10:00** | **DevOps (Işıl / İlay)** | Terminal | **Recovery Step (`docs/10-deployment-plan.md` §10.4):** Simulate a process crash inside the container with `docker compose exec backend sh -c 'kill 1'` → show automatic restart/recovery in ~3 s (`docker compose ps` returns to `Up (healthy)`); run `docker compose down && docker compose up -d` (without `-v` so `mysql_data` is preserved) and verify persisted data remains intact. |
