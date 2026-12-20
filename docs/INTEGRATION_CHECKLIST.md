# Phase 5 integration checklist (run on your own machine and phone)

Automated checks were run in a test environment against the real Flask API using the web build of the app.
**Nothing has been run on a physical phone yet.** This checklist is how you do that.

## A. Start the backend so the phone can reach it

1. Find your laptop's Wi-Fi address (Command Prompt): `ipconfig` -> "IPv4 Address" of the Wi-Fi adapter, e.g. `192.168.1.23`.
2. In `backend\.env` set `HOST=0.0.0.0` (the default `127.0.0.1` only accepts connections from the laptop itself).
3. Allow the port through Windows Firewall (Command Prompt **as Administrator**, once):
   `netsh advfirewall firewall add rule name="Flask 5000" dir=in action=allow protocol=TCP localport=5000 profile=any`
4. Start it: `cd backend`, `.venv\Scripts\activate`, `python run.py`.
5. On the phone's browser open `http://<laptop IP>:5000/api/health`. You must see `"status":"ok"`.
   If not, the problem is network/firewall, not the app. Phone and laptop must be on the same Wi-Fi (guest/"client isolation" networks block this).

## B. Point the app at it

`mobile\.env`: `EXPO_PUBLIC_API_URL=http://<laptop IP>:5000/api` then `cd mobile`, `npx expo start --clear`, scan the QR with Expo Go.
(Restart Expo after every `.env` change.)

## C. Contract check (optional, on the laptop)

With the backend running and the demo data loaded:
`set API_URL=http://127.0.0.1:5000/api` then `node tools\contract_check.js`
It must end with `RESULT: the backend and the app agree.` If it prints MISMATCH lines, the app's types and the API have drifted; send me the lines.

## D. Walk-through on the phone (tick each)

Demo password for seeded accounts: `DemoPass123`.

- [ ] 1. Request an account from the app (new email). Screen says request recorded.
- [ ] 2. Sign in with that account: told it is not approved yet.
- [ ] 3. Admin (<admin@smartmunicipal.test>): Overview -> accounts waiting -> approve as Municipal Engineer.
- [ ] 4. Sign in as the new engineer. New inspection: **Take photo** with the real camera, real GPS fix shown with accuracy, choose category, submit.
- [ ] 5. Result screen shows "Simulated detection". Photo with boxes is visible.
- [ ] 6. Review "Repair needed" -> Request maintenance -> choose officer -> Create.
- [ ] 7. Sign out. Sign in as <officer@smartmunicipal.test>: task visible, Start work, add a repair photo (camera), Mark complete.
- [ ] 8. Engineer: Tasks shows it completed. More -> Reports: open the report, **Open PDF** and check the share sheet opens and the PDF reads correctly.
- [ ] 9. Map tab: real OpenStreetMap tiles appear, markers show, tap a marker opens the inspection. Pick-on-map from New inspection works.
- [ ] 10. Admin: Overview totals, Analytics, Records, Activity log reflect the above.
- [ ] 11. Turn Wi-Fi off on the phone mid-use: screens show an error with Try again; turn it on and Try again recovers.
- [ ] 12. Android only: the hardware Back button goes back one screen, and from a tab does not crash.
- [ ] 13. Admin disables the engineer while the engineer is signed in: next action returns to sign-in with "Your session ended".

## E. What to send back

For anything that fails: the step number, a screenshot, and the backend Command Prompt window text around that moment.

## Known limits (not bugs for this phase)

PDF cannot render Nepali text; map pins at the identical spot overlap; public OSM tile servers are for light use only; due date is typed as YYYY-MM-DD; no login rate limiting yet (Phase 6).
