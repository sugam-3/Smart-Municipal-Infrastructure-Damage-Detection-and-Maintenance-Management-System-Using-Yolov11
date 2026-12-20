# Architecture

```bash
Phone (Expo Go)                     Laptop / server
React Native + TypeScript   HTTP    Flask API  ->  services  ->  SQLAlchemy  ->  MySQL
  screens -> api/ (Axios)  ----->   routes (HTTP only)  rules      models         tables
  secure-store: token                middleware: auth, roles, throttle            uploads/ (photos on disk)
  WebView: Leaflet + OSM tiles       detection/: DetectionProvider (mock today)
```

## Backend (modular monolith, `backend/app`)

- `routes/` read the request and shape the reply only. `services/` hold every business rule. `models/` are the tables.
- `middleware/auth.py`: role from the database, checked before the request body is read. `throttle.py`: login limits.
- `detection/`: the only place that knows how damage is found. Everything else uses `get_provider()`.
- Every answer is `{"data", "meta"}` or `{"error": {"code","message","fields"}}`. Docs at `/api/docs/swagger`.
- Reports are versioned snapshots (a new version on detection and on review); PDFs are built from the snapshot only.
- An audit log records logins, approvals, role changes, reviews, severity overrides, task changes.

## Mobile (`mobile/src`)

- `navigation/` picks screens by role (engineer tabs, officer tabs, admin tabs). `api/` is the only code that talks to the server;
  `api/types.ts` mirrors the API and is verified by `tools/contract_check.js`.
- `components/` is the design system (tokens in `theme/`). Screens never use raw colours or sizes.
- A 401 anywhere ends the session and shows the sign-in screen with a notice.

## Maintenance flow

pending -> assigned -> in_progress -> completed (cancel by engineer/admin). Officers only see and change their own tasks.
