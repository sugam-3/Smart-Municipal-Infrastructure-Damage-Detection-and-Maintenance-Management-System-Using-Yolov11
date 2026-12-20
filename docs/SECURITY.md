# Security notes (Phase 6)

## What is enforced, and where
| Rule | Where | Test |
|---|---|---|
| Passwords stored only as salted hashes (Werkzeug), never returned by the API | services/auth.py, schemas | test_security.py |
| Secrets only in `backend/.env` (ignored by Git); the app holds only the server address | .gitignore, config | secret scan |
| Role checked on the server for every protected route, **before** the request body is read; role comes from the database, not the token | middleware/auth.py `check_access` | role matrix (25 routes x 3 roles + anonymous) |
| Sessions die on logout, password change, role change, disabling | token_version | test_users, test_security |
| Wrong-password guessing slowed: 5 failures per email+address, 30 per address, per 15 min -> 429 with Retry-After; success resets | middleware/throttle.py | 5 tests |
| Account requests limited to 10 per address per hour | same | test_security |
| Uploads: size cap, real image decoding, non-images refused | utils/images.py | test_images, test_security |
| SQL: only SQLAlchemy parameters; search text is not executed | services | test_security |
| Responses: nosniff, no framing, no-referrer, `Cache-Control: no-store` on the API | app/__init__.py | test_security |
| Tampered, unsigned (`alg: none`) and garbage tokens refused | Flask-JWT-Extended | test_security |

## Found and fixed in this phase
1. Input validation ran before the permission check, so a logged-out or wrong-role caller got a 422 describing the route's fields instead of 401/403.
2. A malformed JSON body crashed the error handler (HTTP 500) instead of a clean 400.
3. No login throttling.

## Known limits
- Throttle counts live in server memory: they reset on restart and are per process. Fine for one server; use the database or a shared store for several.
- Behind a reverse proxy, `remote_addr` would be the proxy's address; configure the proxy headers before deploying that way.
- Registering reveals whether an email exists (409). Accepted so applicants get a clear message; it is rate limited.
- The phone talks to the API over plain HTTP on the local network. For anything beyond a demo, serve it over HTTPS.
- `npm audit` reports 3 moderate advisories inside the Expo tooling; they affect development tools, not the code on the phone. Do not run `npm audit fix --force` (it would downgrade Expo).
- `pip-audit` on requirements.txt: no known vulnerabilities (date of this phase).
- Set `SECRET_KEY` to 32+ random characters: `python -c "import secrets; print(secrets.token_hex(32))"`. The server now logs a warning if it is shorter.


## Outside service: OpenStreetMap Overpass (step 8.4)

Off by default. When `OSM_CONTEXT_ENABLED=true`, the backend (never the app) sends a damage's coordinates to the Overpass URL when an engineer asks for the surroundings. The request has a 10 second timeout and failures are not retried. The response is parsed into a small fixed structure before it is stored; nothing from it is run or shown as raw text. Switch it off if coordinates must not leave the municipal network.


## Outside service: Gemini (step 8.5)

Off by default. Needs `LLM_DRAFT_ENABLED=true` plus `GEMINI_API_KEY` and `GEMINI_MODEL` in `backend/.env`; the key is never committed, never sent to the app and never logged (the key goes in a request header, and failures log only the kind of error). Only a fixed list of non-personal inspection facts is sent (see `services/summary.py`). Output is treated as untrusted text: it is length-limited, shown only in an editor, discarded if it contains numbers not in the facts, and saved only when an engineer saves it.


## Repair photo location (step 8.6)

The officer's phone sends its latitude and longitude with each repair photo. They are validated (range, both or neither), stored on the photo record, and shown to nobody except in the distance result of the repair check. A refused location permission only means the place check cannot be made.
