# EARTHBOUND — Phase 3 QA Report (Multiplayer)

## Automated Backend Tests (`pytest -v`)
- `tests/test_api.py`: **4/4 passed** (updated `phase: 3-multiplayer`)
- `tests/test_phase2_game_engine.py`: **2/2 passed**
- `tests/test_phase3_multiplayer.py`: **1/1 passed** — covering:
  - Treasure discovery (out-of-radius `400`, wrong QR `400`, valid discovery + `Relic Seeker +150 XP` unlock, duplicate `409` block)
  - Teams (create with unique `EB-XXXX` invite code, invite player by username, notification delivery, mark-all-read, accept invite, live combined team XP)
  - Leaderboards (`global`, `team`, `weekly`, `nearby` opt-in privacy filter)
  - Events (list seeded events, RSVP join/leave toggle, live participant count)
  - Safety (block player hides them from leaderboards & blocks invites, unblock, submit report, admin review in `/control/reports` & `/control/reports/{id}/review`)

## Frontend Build & Live Browser QA (`http://127.0.0.1:5173/`)
- `tsc --noEmit && vite build`: **PASSED** (`0` errors, built in `8.95s`)
- Verified live with **0 runtime console errors**:
  - Splash badge `PHASE 3 · MUMBAI PILOT BUILD` + header `Arena` tab + Notification Bell
  - Created team `Mumbai Pathfinders` (`EB-158F`) with live XP (`225` → `495 XP` automatically after treasure discovery)
  - Discovered `Tidal Compass Shard` (`EB-TREASURE-MARINE` + `Dev Simulate Proximity`) → `1 / 4` inventory + `Relic Seeker` unlock
  - Verified live `Global`, `Team`, and `Weekly` leaderboard tabs (`495 XP`)
  - RSVPed to `Mumbai Weekend Promenade Discovery` (`1 RSVPs`)
  - Opened Notification Bell → confirmed all 3 live unread notifications → `Mark all read`
  - Verified Control Portal (`Active Phase: 3-multiplayer`, `Safety & Content Reports Queue`, `treasure.discovered` / `team.created` audit logs)
