# EARTHBOUND — Phase 1 QA Report & Verification Checklist

## Automated Backend Tests (`pytest -v`)
- `test_health_endpoint`: **PASSED** (DB connected, honest integration boundaries)
- `test_world_and_missions_seeded`: **PASSED** (Mumbai pilot, candidate locations, exclusion zones, Haversine distances, `pilot_dev_seed` origin flag)
- `test_register_requires_privacy_consent`: **PASSED** (400 when `privacy_consent: false`)
- `test_full_player_auth_privacy_and_mission_lifecycle`: **PASSED** (Register → Email verify + First Signal 50 XP unlock → Privacy-rounded approximate location → Accept mission → Live DB dashboard → RBAC 403 check on `/control/overview` → Advertiser application → Admin login & approval → Forgot/reset password → Account deletion with `DELETE` confirmation)

## Frontend Build & Browser QA (`http://localhost:5173`)
- `tsc --noEmit && vite build`: **PASSED** (0 TypeScript errors, 0 build errors)
- **Splash Screen**: Cinematic Earth horizon artwork + emblem rendered cleanly, no layout issues.
- **Authentication**: Entered platform and signed in as dev admin (`admin@earthbound.dev`).
- **Player Dashboard**: Live DB stats, Daily Mission, Mumbai Pilot Missions, clearly labelled `SPONSORED EXAMPLE`, Treasure Drops preview, Achievements, Upcoming Phases.
- **Earth Explorer (2D Map & 3D Globe)**: MapLibre GL JS dark tiles rendered Mumbai coastline with mission, sponsored, and exclusion markers; Mission Briefing modal opened/closed cleanly; 3D Globe rendered continents, orbital ring, Mumbai Pilot beacon, Pause/Play, and Focus Mumbai Pilot action.
- **Business Portal**: 3 editable illustrative packages + live DB-persisted advertiser/agency application form.
- **Control Portal**: RBAC authorised, live DB counts, advertiser approval queue, integration boundary panel, and audit trail.
- **Profile Page**: Avatar/city/visibility/location opt-in settings and typed-confirm account deletion modal.

## Follow-up Polish Applied After QA
- Added `whitespace-nowrap shrink-0` to `Badge` so XP pills never wrap across two lines.
- Updated Rank tile when 0 player-role accounts exist yet (`Unranked` / `0 player accounts yet`).
- Adjusted `EarthGlobe3D` canvas flex sizing (`min-h-0 flex-1`) so Pause & Focus controls stay visible inside the panel.

## Pending Items for Future Phases (Not Yet Implemented)
- Phase 2: Real GPS proximity check-in, QR/clue/photo verification, XP transaction ledger, anti-cheat velocity checks.
- Phase 3: Teams, invitations, leaderboards, treasure discovery inventory, notifications, blocking/reporting.
- Phase 4: Self-service campaign builder, agency multi-client isolation, billing/invoices/commissions, sandbox payment gateway.
- Phase 5: Server-side AI mission generation with human approval gate, moderation queue, fraud risk scoring dashboard.
- Phase 6: Full PWA service worker, Capacitor Android packaging, Google Play disclosures & signed AAB, cloud deployment.
