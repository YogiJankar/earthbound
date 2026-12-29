# EARTHBOUND — Deployment Guide (Production Checklist)

## 1. Database (Supabase — PostgreSQL + PostGIS)
1. Create a Supabase project and enable the `postgis` extension.
2. Execute `database/migrations/001_initial_postgis_schema.sql` in the SQL Editor.
3. Install `psycopg[binary]` in the backend environment when deploying to PostgreSQL.
4. Set `DATABASE_URL` to your pooled/direct Postgres connection string (SSL required).

## 2. Backend (Render / Container)
- Use `backend/render.yaml` or `backend/Dockerfile`.
- **Mandatory production env vars:**
  - `EARTHBOUND_ENV=production` (disables dev admin seeding, dev email/reset tokens, and `Dev Simulate Proximity`!)
  - `JWT_SECRET_KEY` (strong 48+ byte random secret)
  - `DATABASE_URL`
  - `CORS_ORIGINS=https://your-frontend-domain.com`
  - Optional integrations: `SMTP_HOST`/`SMTP_USER`/`SMTP_PASSWORD`, `AI_PROVIDER`/`AI_API_KEY`, `PAYMENT_PROVIDER`/`PAYMENT_KEY_ID`/`PAYMENT_KEY_SECRET` (Razorpay or equivalent).
- Health check: `GET /api/v1/health`.

## 3. Frontend (Netlify / Static CDN)
- Uses `frontend/netlify.toml` (`npm run build`, publishes `dist`).
- Set `VITE_API_BASE_URL=https://your-api-domain.com/api/v1`.
- Never place backend secrets in `VITE_*` variables.

## 4. Pre-Launch Gate
- Replace `pilot_dev_seed` Mumbai candidate zones only after **in-person safety, accessibility, and permission audits**.
- Delete or rotate any development admin account (`admin@earthbound.dev`).
- Review `docs/PRIVACY_POLICY.md` with legal counsel and host at a live HTTPS URL.
