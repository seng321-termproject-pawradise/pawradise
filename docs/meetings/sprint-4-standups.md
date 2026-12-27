# Sprint 4 Stand-ups

Stand-ups are held asynchronously in the team's WhatsApp group at the Sprint 4 milestones (decision K34). Each record summarises what was done, what is next and any impediment; impediments are also tracked in [`impediment-log.md`](impediment-log.md).

## 21 December 2026

Posted by Işıl Gültekin (Lead Software Architect).

**Done**
- Merged: #158 (backlog traceability), #175 (Docker hardening, recovery and backup), #177 (Sprint 4 decision log), #184 (frontend Sonar fixes), #165 (E2E role and error tests), #166 (final QA report), #168 (deployment portability checks).

**Next and reviewers**
- #173 (reject Pending applications on archive) → review by Efekan.
- #174 (architecture document) → review by İlayda; merged last, after #173.
- #185 and #187 (Fatma) and #189 (İlay) → review by Işıl.
- #164 (acceptance checklist): the US-12 note is to be re-checked; the backend returns 422 for a missing apartment permission, covered by a unit test and the E2E test.
- Usability test (NFR-04) with five users this week (Işıl).

**Impediments**
- Demo and defence date not known → to be announced by the instructor on Teams (I-08).

## 23 December 2026

Answers posted in the team group.

| Member | Done since the last stand-up | Next | Impediments |
|---|---|---|---|
| İlayda Erşin (PO) | Updated US-12 to Pass in the acceptance checklist (#164); all 15 stories verified. Reviewed and approved the architecture document (#174). | Final preparation of the demo after #164 is merged. | None |
| Işıl Gültekin (Architect) | Reviewed and approved #185, #187 and #189 (#189 merged). Added two commits to the architecture document #174 (V2 decided by K25, review notes on session keys, the 401 rule and redirects); approved by İlayda. Studied the sprint process and test types for the defence. | Merge #173, then #174; SonarQube technical debt comments; usability test (NFR-04); defence preparation. | #173 waits for review and #174 depends on it, both needed before the code freeze. #185, #187 and #164 are approved but not merged. |
| Aslınur İlay Tekin (DevOps) | Frontend coverage is now sent to SonarQube (#189, merged); SonarQube Cloud with MySQL tests in CI (#170) and Docker hardening, recovery and backup (#175) completed. Approved #185. | Check CI and Sonar on `develop` after the merges, rehearse the recovery demo, final Docker test from a clean clone after the freeze. | None |
| Efekan Coşkun (QA) | Reviewed the backend changes of #173, ran the MySQL concurrency and regression tests; tests passed and the pull request was approved. | QA checks of the final release and completion of the usability tests. | None |
| Fatma Nur Kodak (Implementation) | Code freeze day: #184 (frontend Sonar fixes) is in `develop`. | #185 (Screen 9 shelter column) and #187 (V2 route rule, K25) wait for review. | On #185 the SonarQube quality gate was red because frontend coverage was not sent to Sonar; solved by #189 (I-07). |
| Şevval Sıla Çelik (SM) | Organised the Sprint 4 board (labels, issues), reviewed #158 and #184, prepared the Sprint 3 retrospective and the impediment log. | Pull requests for the Scrum records (retrospective, stand-ups, impediment log, peer assessment), then `CONTRIBUTIONS.md` and the final release. | Demo date not announced yet (I-08). |
