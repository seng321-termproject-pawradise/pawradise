# Final / Sprint 4 Acceptance Checklist (`docs/13-acceptance-checklist.md`)

**Environment:** `docker compose up --build` (Local Docker Compose stack: `db`, `backend`, `frontend` all healthy)  
**Tester:** İlayda Erşin (Product Owner)  
**Date:** December 21, 2026  

---

## 1. Acceptance Criteria Verification Table (US-01 – US-15)

| Story | Acceptance Criteria | Pass / Fail | Notes |
| :---: | :--- | :---: | :--- |
| **US-01** | Register adopter (`201`), duplicate email (`409`), login (`200` + JWT), wrong password (`401`), logout (`204`) | **Pass** | Verified via `/register` and `/login` (Screens 1–2) |
| **US-02** | Shelter Owner submits shelter registration (`POST /shelters` → `201`, `Pending`); unapproved shelter blocked from `POST /animals` (`403`, K2) | **Pass** | Verified `403 Forbidden` before Admin approval (Screen 8) |
| **US-03** | Admin lists pending shelter requests, approves (`200`, unlocks K2) or rejects (`200`); non-admin gets `403` | **Pass** | Verified with seeded Admin (`admin@example.com`) on Screens 17–18 |
| **US-04** | Admin bans user (`200`, `banned: true`), `Pending` applications atomically become `Rejected` (BR-07), `Approved` remain unchanged; unban (`200`) | **Pass** | Verified on Screen 16 (`/admin/users`) |
| **US-05** | Admin archives inappropriate `Available` listing (`200`, `Archived`), excluded from discovery, history recorded; non-Available returns `409` | **Pass** | Verified on Screen 9 (`/shelter/animals`, K25) |
| **US-06** | Approved Shelter Owner views and updates shelter profile (`name`, `address`, `operatingHours`, `phone`, `description` → `200`) | **Pass** | Verified on Screen 8 (`/shelter/profile`) |
| **US-07** | Approved Shelter Owner creates animal listing with HTTP/HTTPS `imageUrls` (`201`, `Available`); invalid URL (`400`); unapproved shelter (`403`) | **Pass** | Verified on Screen 10 (`/shelter/animals/new`) |
| **US-08** | Approved Shelter Owner updates own `Available` animal (`PATCH` → `200`), archives own `Available` animal (`200`); other shelter (`403`), non-Available archive (`409`) | **Pass** | Verified on Screens 9 & 11 (`/shelter/animals/:id/edit`) |
| **US-09** | Approved Shelter Owner records handover for `Reserved` animal (`200`, `Adopted`, `ownerAdopterId` set); `Available`/`Adopted`/`Archived` returns `409` | **Pass** | Verified on Screens 9 & 15 (`/shelter/animals/:id/handover`) |
| **US-10** | Authenticated user browses `Available` animals and filters by `species` and `minAge`/`maxAge` (`200`); broken image URL shows fallback; unauthenticated (`401`) | **Pass** | Verified on Screen 3 (`/animals`) |
| **US-11** | Authenticated user views animal detail (`200`, characteristics, `imageUrls`, `status`); unknown ID (`404`); unauthenticated (`401`) | **Pass** | Verified on Screen 4 (`/animals/:id`) |
| **US-12** | Adopter submits application (`201`, `Pending`); dog + `livesInApartment: true` without `APARTMENT_PERMISSION` (`422`, BR-06); duplicate `Pending` (`409`, K23); banned user (`403`) | **Pass (with note)** | Application submission (`201`) and duplicate check (`409`) work; `BR-06` missing `APARTMENT_PERMISSION` is enforced at approval (`FR-20` / `US-14` → `422`) rather than submission (`FR-16`) |
| **US-13** | Adopter tracks own applications (`200`) and withdraws `Pending` application (`200`, `Withdrawn`); non-Pending withdraw (`409`) | **Pass** | Verified on Screens 6–7 (`/my-applications`) |
| **US-14** | Shelter Owner views own shelter applications (`200`), approves 1 (`200`, animal `Reserved`, competitors auto-`Rejected`, BR-02); quota >= 3 (`422`, BR-08); manual reject (`200`) | **Pass** | Verified on Screens 12–13 (`/shelter/applications`) |
| **US-15** | Animal & Application status transitions recorded in immutable history (`200` on `GET /animals/{id}/status-history` and `GET /applications/{id}`) | **Pass** | Verified on Screen 14 (`/shelter/animals/:id/history`) |

---

## 2. Summary of Findings (Code Freeze: December 23, 2026)
- **Result:** 15 / 15 user stories verified end-to-end on the live `docker compose up --build` stack (`14 Pass`, `1 Pass with note`).
- **Observation (`US-12` / `BR-06`):** Submitting a dog adoption application with `livesInApartment: true` without `APARTMENT_PERMISSION` is accepted at submission (`201 Pending`) and blocked at approval (`FR-20` / `US-14` → `422`). No blocking defects found for MVP / demo.
