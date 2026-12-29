# EARTHBOUND — Phase 2 QA Report (Game Engine)

## Automated Backend Tests (`pytest -v`)
- `tests/test_api.py`: **4/4 passed** (updated expected XP to `125` after `Zone Scout +75 XP` auto-unlock and `phase: 2-game-engine`)
- `tests/test_phase2_game_engine.py`: **2/2 passed**
  - Reusable mission templates (`geo_plus_mcq`, `geo_plus_text_clue`, `geo_plus_qr`, `geo_plus_photo_clue`, `time_based_walk`)
  - Out-of-radius GPS check-in rejected (`400`), in-radius accepted
  - MCQ verification (`Arc of the Arabian Sea` → `+150 XP`, farming repeat blocked with `409`)
  - Normalized text clue verification (`"  art   deco "` → verified)
  - Impossible-travel velocity anti-cheat check (`Fort` → `Bandra` instant jump flagged `impossible_travel_speed:...`)
  - QR checkpoint verification + `Safe Pathfinder (+100 XP)` + `Mumbai Pioneer (+250 XP)`
  - Photo evidence moderation queue: invalid type rejected (`400`), valid upload held as `pending_review`, duplicate SHA-256 hash flagged `duplicate_image_evidence`, moderator approval awards `+130 XP`
  - Append-only `xp_transactions` ledger matched exact total (`1185 XP`, Level `3`, `7` transactions)

## Frontend Build & Live Browser QA
- `tsc --noEmit && vite build`: **PASSED** (0 errors)
- Verified end-to-end live gameplay on **Arc of the Arabian Sea**:
  - Safety acknowledgement recorded
  - Stage 1 `Dev Simulate Proximity` → `VERIFIED (0m from target)`
  - Stage 2 MCQ `West` → `VERIFIED` + `Mission Verified! +150 XP Awarded` celebration banner
  - Home Dashboard updated to `225 XP · 225/500 to LVL 2`, `Missions Accepted: 1 (1 completed)`, `Discoveries: 1`, `Daily Streak: 1d`, `Zone Scout` unlocked, and live **XP Activity Ledger** showing both DB transactions
  - Control Portal verified: 5 KPI cards, **Photo Evidence Moderation Queue**, `Active Phase: 2-game-engine`, and audit trail (`mission.completed`, `mission.accepted`, `user.login`)
- Follow-up polish applied: updated splash header badge to `Phase 2 · Mumbai Pilot Build` and smoothed modal handoff on `Accept & Play Mission`.
