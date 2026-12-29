# EARTHBOUND
**THE WORLD IS YOUR PLAYGROUND.**

A real-world multiplayer exploration, discovery, mission, treasure hunting, and commercial advertising platform. **Phases 1–6 (Foundation → Game Engine → Multiplayer → Commercial Platform → Admin & AI Mission Engine → Release Preparation)** are built in this repository.

> **Important honesty note:** This repository runs locally in development mode with SQLite and clearly labelled sandbox/fallback boundaries (`pilot_dev_seed`, `rule_based_dev_fallback`, `sandbox` billing). Production deployment, Supabase PostGIS migration, live payment/AI/SMTP credentials, legal review of the Privacy Policy, and Google Play approval have **not** been performed yet.

## Platform Ecosystem
1. **EARTHBOUND PLAYER** — Cinematic splash screen, auth (register, login, email verify, forgot/reset password, typed-confirm `DELETE` account deletion), live Dashboard + XP Activity Ledger, Earth Explorer (**MapLibre GL JS** + **3D Canvas Earth Globe** + offline tactical fallback), interactive multi-stage **Mission Runner** (`geo_proximity`, `mcq`, `text_answer`, `qr`, moderated `image_evidence`).
2. **EARTHBOUND ARENA (Multiplayer)** — Teams with `EB-XXXX` invite codes & username invites, digital Treasure Hunts & Collection Inventory, live multi-scope Leaderboards (`global`, `city`, `nearby` opt-in, `weekly`, `monthly`, `team`), Events RSVP, Notification Bell inbox, player blocking & reporting.
3. **EARTHBOUND BUSINESS** — Commercial Studio with campaign builder (draft → admin review → sandbox payment → active), strictly isolated Agency workspaces & client brands (`15%` default commission), automatic GST invoices (`EB-INV-YYYY-XXXX`), `measured` vs. `verified` analytics, CSV report export, and editable commercial packages.
4. **EARTHBOUND CONTROL** — RBAC-protected admin platform with **Operations & Queues** (photo evidence moderation, advertiser/campaign approvals, safety reports, fraud flags, honest `Live` vs. `Sandbox` revenue), **AI Mission Studio** (safety keyword + exclusion-zone screening, mandatory human approval), **Missions & Cities Governance** (multi-city expansion with zero code rewrites), and **Analytics & Risk**.

## Quick Start

### Linux / macOS
```bash
./scripts/dev.sh
```

### Windows (PowerShell)
```powershell
.\scripts\dev.ps1
```

**Dev-only admin account** *(disabled outside development)*:
- Email: `admin@earthbound.dev`
- Password: `EarthboundDev!2026`

## Automated Tests
Run each suite from `backend/`:
```bash
.venv/bin/pytest -v tests/test_api.py
.venv/bin/pytest -v tests/test_phase2_game_engine.py
.venv/bin/pytest -v tests/test_phase3_multiplayer.py
.venv/bin/pytest -v tests/test_phase4_commercial.py
.venv/bin/pytest -v tests/test_phase5_admin_ai.py
```

## Key Documentation
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)
- [`docs/API.md`](docs/API.md)
- [`docs/SECURITY_PRIVACY.md`](docs/SECURITY_PRIVACY.md)
- [`docs/PRIVACY_POLICY.md`](docs/PRIVACY_POLICY.md) *(draft for legal review)*
- [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md)
- [`docs/COMMERCIAL_OPS_GUIDE.md`](docs/COMMERCIAL_OPS_GUIDE.md)
- [`docs/PLAY_STORE_CHECKLIST.md`](docs/PLAY_STORE_CHECKLIST.md)
- QA Reports: `docs/QA_PHASE1.md` – `docs/QA_PHASE5.md`
