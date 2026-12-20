# Demo guide (final review)

## Before the demo (do the day before, and again 30 minutes before)
1. Laptop and phone on the same Wi-Fi (not a guest network). `ipconfig` -> update `mobile\.env` if the IP changed.
2. `cd backend`, `.venv\Scripts\activate`, `flask --app run.py db upgrade`, then **reset to clean sample data**:
   `flask --app run.py reset-demo --yes` (erases ALL records and photos, reloads the sample data).
3. Decide which optional services to show (all are off by default, see README). If you switch on the surroundings lookup or Gemini,
   test it once the day before; both need internet and have usage limits. Without them, everything still works.
4. `python run.py` (HOST=0.0.0.0 in `.env`), check `http://<IP>:5000/api/health` on the phone.
5. `cd mobile`, `npx expo start --clear`, open in Expo Go. Sign in once as each role to confirm.
6. Charge the phone, allow camera and location for Expo Go. Have a real damaged surface (or a printed photo) and an **A4 sheet** ready.
7. Keep a laptop browser tab open on `/api/docs/swagger` and the database tables ready (`SHOW TABLES;`).

## Script (about 10 minutes)
1. **Problem and roles** (30 s): three roles, server-enforced permissions.
2. **Engineer**: New inspection -> take a real photo with the A4 sheet beside the damage, GPS fix with accuracy, category.
   If a similar report exists within 15 m, the app warns (duplicate check). Submit.
   Say clearly: *detection is simulated; the trained model is being prepared by the AI team and plugs in behind the same provider.*
3. **Result:** boxes and severity. **Set scale**: tap the two ends of the A4 sheet, choose A4 long side 297 mm; sizes in mm appear, and
   severity is now judged on real size. Show the **Priority** line and what it is made of.
4. **Surroundings** (only if switched on): Check surroundings -> road type and schools or hospitals nearby add priority points.
5. **Summary**: Draft summary -> edit -> Save. Say whether the draft came from the template or Gemini; the saved summary says so too.
6. Change one severity (override is audited). Review "Repair needed". **Request maintenance**: priority, due date, assign officer.
7. **Officer** (sign out, sign in): only own tasks, Start work, repair photo (the phone's location goes with it), Mark complete.
8. **Engineer**: the task shows **Repair check**: place check and original-photo check, and "damage no longer detected: not available yet"
   (needs the model). Reports -> Open PDF (versioned snapshots; includes scale, priority, summary).
9. **Map**: markers by severity, tap one, pick location on map. **Admin**: approve a pending account, Overview, Analytics by ward, Activity log.
10. **Security/engineering** (1 min): hashed passwords, JWT revocation, login throttling, 233 tests, contract check, outside services off by default.

## Say honestly (examiners will ask)
- **"Is the AI real?"** Not yet: detection is simulated and labelled so everywhere. The system is ready for the trained model
  (provider, outline storage, checks, dataset and training kit). Accuracy cannot be claimed until the AI team reports test-set numbers.
- **"How accurate are the millimetres?"** Approximate: the sides of the damage box, marked by hand, roughly 1 to 2 percent marking error,
  valid only if the reference and the damage lie on the same flat surface photographed straight on.
- **"Is the severity a standard?"** No: draft bands based on common inspection practice, awaiting the supervisor's confirmation.
- **"Does the AI verify repairs?"** Two of three checks work (location and not-the-original photo). The third needs the model.
- **"Does Gemini write the report?"** Optional wording help only, off by default; the engineer edits and saves, and the saved summary says
  when AI helped. Without it, a template is used.

## Things to avoid or be ready for
- Type inspection text in **English**: the PDF cannot draw Nepali (Devanagari) text; it prints `[text not shown in PDF]` instead.
- Pins at an identical spot overlap on the map.
- If a screen shows "Cannot reach the server": Wi-Fi or firewall, press Try again.
- The public OpenStreetMap services (tiles, Overpass) may be slow or limited at the venue; the app keeps working without Overpass.
