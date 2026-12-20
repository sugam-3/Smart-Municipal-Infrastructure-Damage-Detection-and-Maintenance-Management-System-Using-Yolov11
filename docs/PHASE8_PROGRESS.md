# Phase 8 progress record: the system follows the target architecture

Date finished (system side): 2026-12-20. The trained model does not exist yet; every detection is still simulated and labelled so.

## What was built

| Step | Feature | Where it lives | New endpoint(s) |
| --- | --- | --- | --- |
| 8.1 | Duplicate check within 15 m (same category) | `services/duplicates.py`, mobile `NearbyNotice` | `GET /api/inspections/nearby` |
| 8.2 | Measuring in mm from a reference object marked on the photo | `services/measurement.py`, mobile `ScaleScreen` | `PUT/DELETE /api/inspections/<id>/calibration` |
| 8.3 | Severity from real size; priority score 0 to 100 | `services/severity.py`, `services/rules.py`, `config/severity_bands.py` | (in inspection detail) |
| 8.4 | Roads and sensitive places nearby (OpenStreetMap Overpass), feeding priority | `services/surroundings.py` | `POST /api/inspections/<id>/context` |
| 8.5 | Summary draft: template, optional Gemini; engineer edits and saves | `services/summary.py` | `POST .../summary/draft`, `PUT .../summary` |
| 8.6 | Repair checks (place, not the original photo, damage gone) | `services/repair_check.py` | `POST /api/maintenance/<id>/verify`; photo upload now takes a location |
| 8.7 | Model-ready backend (YOLO provider, outlines) and the AI team kit | `detection/yolo.py`, `ai/` | (none) |

Migrations in order: `6248e6ae8389` (core) -> `8f2c1a7d9b10` (scale) -> `b41d5e8c3a72` (context) -> `c7a92e4d1f58` (summary) ->
`d3e8b6a41c97` (repair check, photo location) -> `e5a2c7d94b18` (detection outline). Run `flask --app run.py db upgrade`.

## Settings added to `backend\.env` (all optional, all off by default)
`OSM_CONTEXT_ENABLED`, `OVERPASS_URL` · `LLM_DRAFT_ENABLED`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_URL` ·
`DETECTION_PROVIDER` (mock or yolo), `YOLO_MODEL_PATH`, `YOLO_CONFIDENCE`. Fixed in code: `DUPLICATE_RADIUS_M=15`, `REPAIR_RADIUS_M=50`.
Secrets stay only in `.env`; the Gemini key is never sent to the app or logged. `check_gemini.py` diagnoses Gemini settings.

## Checks run (in the build sandbox, not on Windows or a phone)
- Backend tests: **233 passed** (156 at the start of Phase 8). The tests ignore `.env` switches for outside services.
- App/API contract check: agrees. `npx tsc --noEmit`: clean. Each migration was run up, down and up, and autogenerate found no drift.
- Browser tests of the web build against the real backend: duplicates 7/7, measuring 16/16, surroundings 8 of 9 (the miss was a wording
  mismatch in the test, not the app), summary with a fake Gemini service 8/8, flagged repair 8/8.
- Outside services were only tested against local fake servers, never the real Overpass or Gemini from the sandbox. The user's own run of
  Gemini reached Google, which returned a quota error for the chosen model (`limit: 0` on the free tier); another model is needed.

## Not yet done or not yet proven
1. **Nothing has been tried on a phone** by the system team since Phase 5: the checklist `docs/INTEGRATION_CHECKLIST.md`, the A4 measuring test
   and the repair-photo location test are outstanding.
2. **The trained model does not exist.** `YoloDetectionProvider` was tested only with a stand-in model, never with real weights or the real
   `ultralytics` library. The Colab notebook has not been run.
3. **Severity bands, priority points, the 50 m repair radius and the OSM point values are drafts** until the supervisor confirms them.
4. The "damage no longer detected" check needs the model, so no repair can reach "verified" yet.
5. Real Overpass was not tried from the sandbox; OpenStreetMap data for Nepal may be incomplete.

## Honest claims for the report
- Say "detection is simulated for now", with the architecture ready for the model, until test-set numbers exist.
- Sizes are approximate box sides from a hand-marked reference. Do not call them surveyed measurements.
- Severity and priority follow draft rules a human engineer can override and review; the system never decides repairs.
- Gemini and Overpass are optional add-ons that send non-personal facts or coordinates to outside services and are off by default.
- Repair checks help the engineer; they never close or cancel work by themselves.

## Known limits carried over
PDF cannot draw Nepali text · map pins at the same spot overlap · public OSM tile and Overpass services have usage limits ·
due date is typed as YYYY-MM-DD · login throttle is in memory (resets on restart) · plain HTTP on the local network ·
officer repair-photo screen still offers Gallery.

## Next (outside the system code)
Phone checks; supervisor confirmation of the draft rules; the AI team collects, labels and trains (see `ai/README.md`); then switch on the
model and fix what the first real run shows; final end-to-end rehearsal using `docs/DEMO_GUIDE.md`.
