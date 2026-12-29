# EARTHBOUND — Architecture Plan (Phase 1 Foundation)

## Product Ecosystem
All three products share a single FastAPI backend, normalized database schema, and RBAC permission layer:
1. **EARTHBOUND PLAYER** — Free-to-play browser game (Splash, Auth, Dashboard, Earth Explorer with 3D Globe + 2D MapLibre, Profile/Privacy).
2. **EARTHBOUND BUSINESS** — Commercial portal (illustrative configurable packages, advertiser & agency onboarding applications, future campaign management & billing in Phase 4).
3. **EARTHBOUND CONTROL** — RBAC-protected central administration platform (real DB metrics, advertiser approval queue, safety governance, integration health, audit trail).

## Stack & Lightweight Dev Strategy
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, MapLibre GL JS + lightweight HTML5 Canvas 3D Earth Globe (no heavy Three.js bundle so ordinary laptops and Android phones stay fast).
- **Backend**: Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic v2, stdlib `scrypt` password hashing, pure-Python HS256 JWT (zero C-extension build friction on Windows/Linux).
- **Database**:
  - Production migration: `database/migrations/001_initial_postgis_schema.sql` (PostgreSQL + PostGIS + Supabase RLS policies).
  - Dev fallback: SQLite (`backend/earthbound_dev.db`) with foreign keys enabled so Phase 1 runs immediately without local Postgres installation.
- **External Integration Boundaries**: Supabase Auth/Storage, Google OAuth, Server-side AI Mission Engine (Phase 5), India Payment Provider Sandbox (Phase 4), and SMTP Email all sit behind env-driven configuration flags and honestly report their active state via `/api/v1/health`.

## Phase Roadmap
- **Phase 1 (Current — Foundation)**: Brand, splash screen, auth (register/login/verify/forgot/reset/delete), RBAC, player dashboard, 3D Earth + MapLibre Explorer, Mumbai pilot candidate seed, safety exclusion zones, Business onboarding, Control overview, automated API tests.
- **Phase 2 (Game Engine)**: Full GPS proximity check-in, clue/QR/photo verification, anti-cheat velocity checks, XP transaction ledger, mission completion.
- **Phase 3 (Multiplayer)**: Teams, invitations, leaderboards (city/state/national/global), treasure discovery inventory, notifications, blocking/reporting.
- **Phase 4 (Commercial)**: Self-service campaign builder, agency multi-client isolation, billing/invoices/commissions (sandbox payment gateway), downloadable analytics.
- **Phase 5 (Admin & AI)**: Server-side AI mission generator with human approval gate, moderation queue, fraud risk scoring dashboard.
- **Phase 6 (Release)**: Service Worker PWA, Capacitor Android packaging, Google Play disclosures & signed AAB, production deployment.
