# EARTHBOUND API Reference (Phase 1 — `/api/v1`)

Interactive OpenAPI docs are served live by FastAPI at `http://127.0.0.1:8000/docs`.

## Health & Boundaries
- `GET /api/v1/health` — Database status, active phase, and honest status of external integrations (Supabase, OAuth, AI, Payments, SMTP).

## Authentication (`/api/v1/auth`)
- `POST /register` — Create player account (requires `privacy_consent: true`). Returns JWT + `dev_verification_token` in dev mode when SMTP is unconfigured.
- `POST /login` — Authenticate with email/password. Returns HS256 JWT + user profile.
- `POST /logout` — Log sign-out audit event.
- `GET /me` — Current authenticated user profile, preferences, and stats.
- `POST /verify-email` — Consume single-use hashed token, mark verified, unlock **First Signal (+50 XP)**.
- `POST /forgot-password` — Neutral response; creates single-use reset token (`dev_reset_token` returned in dev mode only).
- `POST /reset-password` — Consume reset token and update scrypt password hash.
- `DELETE /me` — Permanent account & data deletion (requires `confirm_text: "DELETE"`).

## Players (`/api/v1/players`)
- `GET /profile` / `PATCH /profile` — Update username, city, avatar, language, visibility, opt-in approximate location (server-rounded to ~440m grid).
- `PATCH /preferences` — Notification & reduced-motion preferences.
- `GET /dashboard` — Real DB-computed player level, XP bar, rank, accepted missions, Mumbai pilot missions, treasures, achievements.

## World & Missions (`/api/v1/world`, `/api/v1/missions`)
- `GET /world/cities` — Configured pilot cities.
- `GET /world/locations?city_slug=mumbai&include_exclusions=true` — Candidate public locations and safety exclusion zones.
- `GET /world/treasures` — Digital collectible previews.
- `GET /missions?category=&difficulty=&sponsored_only=&search=&lat=&lng=` — Filter missions with live Haversine distance sorting.
- `GET /missions/{mission_id}` — Detailed briefing & safety guidance.
- `POST /missions/{mission_id}/accept` — Accept mission (rejects restricted exclusion zones).

## Business (`/api/v1/business`)
- `GET /packages` — Editable illustrative commercial packages (`Discovery Starter`, `City Explorer`, `National Expedition`).
- `GET /applications/mine` — Current user's advertiser/agency onboarding applications.
- `POST /applications` — Submit advertiser or agency application for admin approval.

## Control / Admin (`/api/v1/control` — RBAC Protected)
- `GET /overview` — Real DB metrics, pending advertiser queue, recent audit trail. Players receive `403`.
- `PATCH /advertisers/{application_id}/status?new_status=approved|rejected|paused` — Approve/reject applications with audit log entry.
