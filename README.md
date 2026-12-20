# Smart Municipal Infrastructure Damage Detection and Maintenance Management System

Mobile app (React Native + Expo, TypeScript) and REST API (Flask, SQLAlchemy, MySQL) for inspecting
roads, bridges and public infrastructure, reviewing damage, and managing maintenance work.

**Status:** the system layer is complete (Phase 8 finished on the system side). Damage detection is **simulated**
by `MockDetectionProvider` until the AI team delivers a trained model; the system is ready to take it (`docs/AI_INTEGRATION.md`,
`ai/`). Every simulated result is labelled as such.

**Beyond basic inspection:** duplicate check within 15 m, measuring in mm from a reference object, severity and priority rules,
optional OpenStreetMap surroundings, an editable summary (template, or Gemini if switched on), and repair checks.
Details and limits: `docs/PHASE8_PROGRESS.md`.

## Roles
Municipal Engineer (inspect, review, request maintenance) · Maintenance Officer (own assigned tasks) ·
Administrator (accounts, records, analytics, activity log). Enforced on the server.

## Run it (Windows, Command Prompt)
Backend:
```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      (then edit .env: SECRET_KEY, DATABASE_URL, SEED_PASSWORD)
flask --app run.py db upgrade
flask --app run.py seed
python run.py
```
Mobile:
```
cd mobile
npm install
(create mobile\.env with EXPO_PUBLIC_API_URL=http://<laptop IP>:5000/api)
npx expo start --clear
```
Phone setup details: `docs/INTEGRATION_CHECKLIST.md`. Demo accounts after seeding (password = your SEED_PASSWORD):
`admin@`, `engineer@`, `officer@`, `officer2@`, `pending@smartmunicipal.test`.

## Checks
- Backend tests: `cd backend` then `python -m pytest -q` (needs `TEST_DATABASE_URL`, a database ending in `_test`).
- App/API agreement: `node tools\contract_check.js`
- Types: `cd mobile` then `npx tsc --noEmit`
- API docs: `http://localhost:5000/api/docs/swagger`

## More
`docs/PHASE8_PROGRESS.md` · `docs/ARCHITECTURE.md` · `docs/AI_INTEGRATION.md` · `ai/README.md` · `docs/database.md` · `docs/SECURITY.md` · `docs/INTEGRATION_CHECKLIST.md` · `docs/DEMO_GUIDE.md`

## Map data
Maps use OpenStreetMap tiles (© OpenStreetMap contributors, shown on the map). The public tile server is meant
for light use; for a deployed system use a tile provider or your own server (set `EXPO_PUBLIC_TILE_URL`).

## Optional services (all off by default; set in `backend\.env`)
| Setting | Turns on | Sends to an outside service |
| --- | --- | --- |
| `OSM_CONTEXT_ENABLED=true` | Roads and schools or hospitals nearby (priority points) | The damage's coordinates, to OpenStreetMap's Overpass |
| `LLM_DRAFT_ENABLED=true` + `GEMINI_API_KEY` + `GEMINI_MODEL` | Gemini wording for the summary draft | Non-personal inspection facts, to Google |
| `DETECTION_PROVIDER=yolo` + `YOLO_MODEL_PATH` | The trained model (when it exists) | Nothing (runs on the laptop) |

## Known limits
PDF reports cannot draw Nepali (Devanagari) text: it is replaced by `[text not shown in PDF]` (the app and the data keep it).
Detection is simulated until a model is trained. Pins at an identical spot overlap on the map.
Sizes in mm are the sides of the damage box, approximate, and need a reference object in the photo. Severity bands and priority points are
draft values waiting for the supervisor's confirmation. The full list is in `docs/PHASE8_PROGRESS.md`.
