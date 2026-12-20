# Phase 8 plan: following the target architecture

Rule kept: no model is trained or downloaded yet. `MockDetectionProvider` stays the only detector, and every result is labelled simulated
until a trained model exists. Steps below are built and confirmed one at a time.

## Decisions (made on 2026-12-19; change them by telling the assistant)
| Topic | Decision |
|---|---|
| Measurement scale | A reference object of known size in the photo (for example an A4 sheet or a 30 cm ruler). Chosen as the recommended option. |
| Severity bands | **Assumed**: drafted from published pavement-distress practice, in one settings file. The supervisor must confirm them, or the proposal's table replaces them. |
| Gemini report draft | **Assumed**: optional, off by default. Key only in `backend/.env`. Without it the template report is used. |

## Order
| Step | What | Needs the trained model? | Status |
|---|---|---|---|
| 8.1 | Duplicate check within 15 m (endpoint, warning when creating, list on the detail screen) | No | Done |
| 8.2 | Measurement: the engineer marks a reference object on the photo; box sizes in mm; scale saved in every report version | Mock is enough to build | Done. Polygon/mask storage moved to 8.7, because nothing can use it until the real model produces masks |
| 8.3 | Rules engine: severity bands from mm, priority score | No | Done. Bands are DRAFT values in `backend/app/config/severity_bands.py`; the supervisor must confirm them |
| 8.4 | OSM context (Overpass) feeding the priority score | Needs internet | Done. Off by default (`OSM_CONTEXT_ENABLED`); engineer taps Check surroundings; result stored |
| 8.5 | Summary draft: template always, Gemini optional; engineer edits and saves | Needs a key for Gemini | Done. Gemini off by default; a template draft always works |
| 8.6 | Repair verification: three checks and an outcome | Partly: damage-gone check needs the model | Done. Place and not-the-original checks work now; the damage-gone check says "not available" until the trained model exists |
| 8.7 | Model-ready system (YOLO provider, outline storage) and the AI team kit (dataset guide, checkers, Colab notebook) | Yes, to finish | Done on the system side; waiting for a trained model. See `docs/AI_INTEGRATION.md` and `ai/` |

## Measurement, as built in 8.2
Sizes are the width and height of each detection **box** (not the true crack length or pothole area) and are only close to true when the reference object and the damage lie on the same surface and the photo faces it straight on. Marking by hand on a phone screen gives roughly 1 to 2 percent error from the marking alone. Changing or removing the scale saves a new report version; a reviewed inspection keeps its scale.


## Rules engine, as built in 8.3

- **Severity from real size.** When the photo has a scale, severity is judged on the longer side of each box in mm, using the bands in `app/config/severity_bands.py`. Without a scale it falls back to the old share-of-photo rule, and the screen and PDF say which basis was used.
- **Recomputed when the scale changes.** Setting or clearing the scale recalculates the system severity of the latest run. An engineer's manual severity is never overwritten.
- **Priority score (0 to 100).** Points for the worst severity (Low 10, Medium 35, High 60, Critical 80) plus 2 per extra damage area, up to 10. Cut-offs: below 25 low, 25 normal, 50 high, 75 urgent. The score is computed when read, not stored. It is shown on the inspection, in report versions and the PDF, and gives a new maintenance request its default priority. 8.4 will add a "road context" term.
- **Draft status.** The bands are based on common inspection practice, not a municipal standard. Confirm them before describing the system as using a standard. Sizes are box sides, so a diagonal crack is under-measured.


## Surroundings from OpenStreetMap, as built in 8.4

- **Off by default.** Set `OSM_CONTEXT_ENABLED=true` in `backend/.env` to switch it on. The app hides the button while it is off.
- **What is sent.** Only the damage's latitude and longitude go to the public Overpass service (`OVERPASS_URL`, default overpass-api.de). No photo, name or account detail leaves the system.
- **When.** Only when an engineer (owner) or an administrator taps Check surroundings or Refresh surroundings. It never runs on its own, so a service outage cannot block creating or reviewing an inspection. On failure the inspection is unchanged and the app shows "try again later".
- **What it finds.** The busiest road within 30 m and the nearest school, kindergarten, college, hospital or clinic within 200 m.
- **Stored, not repeated.** The answer is saved on the inspection (`context_json`) with the time. A new report version is saved when it is fetched. Reports and the PDF read the stored copy.
- **Effect on priority.** Road points (motorway, trunk, primary 10; secondary 7; tertiary 5; residential 3; others 2 or 0) plus place points (hospital 5, school 4, kindergarten 4, college 4, clinic 3; at most 10). These are draft values in `severity_bands.py`. They raise the priority, never the severity, so a Medium pothole on a main road near a school can be High priority.
- **Limits.** OpenStreetMap data can be incomplete or out of date, especially for roads and places in Nepal. The public service has fair-use limits, so for deployment use your own Overpass server or a hosted one.


## Summary draft, as built in 8.5

- **The engineer writes the summary.** The app builds a draft; the engineer edits it and saves it. Nothing is ever saved automatically. The saved summary goes into a new report version and the PDF.
- **Template first.** With Gemini off (the default), the draft is a plain template filled from the inspection's facts: damage type, severity, size in mm when a scale exists, priority, road and nearby places.
- **Gemini is optional.** Set `LLM_DRAFT_ENABLED=true`, `GEMINI_API_KEY` and `GEMINI_MODEL` in `backend/.env`. Copy the model name from Google AI Studio, because model names change. The key stays on the server and is never sent to the app or written to logs.
- **What Gemini receives.** Only the facts listed in `summary.facts()`: damage types, severities, sizes, ward number, priority, nearby road type and places, and whether the detection is simulated. Not the photo, coordinates, address, the engineer's notes, or any name.
- **Guards.** If Gemini is unreachable, answers oddly, or writes any number that is not in the facts, the template draft is shown instead, with a note. The screen says when a draft came from Gemini, and the saved summary and the PDF record that the starting draft was AI-assisted.
- **Limits.** Gemini only improves wording. It can still word facts badly, so the engineer must read the draft. Using an outside AI service may need your institution's approval.


## Repair verification, as built in 8.6

When an officer completes a task, the server makes three checks on the repair photos and stores the result with the task. Engineers and administrators can make the checks again.

| Check | Passes when | Notes |
| --- | --- | --- |
| Photo taken at the damage | a repair photo's GPS is within 50 m of the inspection (`REPAIR_RADIUS_M`, draft) | The phone's location is sent with the photo. No location gives "could not be told", never a pass. |
| Not the original photo | no repair photo is the same file as the photo of the damage | Catches an exact reuse only. A different photo of the same spot passes. |
| Damage no longer detected | the detector finds nothing in the repair photo | Needs the trained model. The test detector invents results, so this check says "not available yet" and is never used to judge a repair. |

**Outcome:** `flagged` if any check failed; `verified` only if all three passed; otherwise `needs_review`, which means the engineer looks at the photos. The checks never close, cancel or reopen a task. Flagged and needs-review tasks show a line in the task list.

**Limits:** GPS is only as good as the phone (indoors, under bridges and in narrow streets it can be off by tens of metres), and a person can still photograph a different spot at the right place. Until the model exists, `verified` cannot happen, so the engineer's review stays the real decision.
