# EARTHBOUND — Deployment Guide (Supabase + Render + Netlify)

This guide uses the exact configuration files already in this repository. Never commit real secrets or paste service-role keys into `VITE_*` frontend variables.

---

## 1. Database — Supabase (PostgreSQL + PostGIS)

1. Create a new project at [supabase.com](https://supabase.com) (recommended region: **Mumbai / `ap-south-1`** for lowest latency on the Mumbai pilot).
2. Open **SQL Editor → New Query**, paste the full contents of [`database/migrations/002_sync_orm_and_postgis.sql`](../database/migrations/002_sync_orm_and_postgis.sql), and click **Run**.
   - Enables the `postgis` extension.
   - Creates all **38 tables** matching the live Phase 1–6 SQLAlchemy ORM schema.
   - Adds a generated PostGIS `geo_point` column + GiST index on `locations`.
   - Enables **Row Level Security (RLS)** on every table with no public `anon` policies, so all client access goes through the authenticated FastAPI API.
   - *(Note: `001_initial_postgis_schema.sql` is the earlier Phase 1 draft and is kept only for historical reference.)*
3. Copy your **Connection String** from **Project Settings → Database → Connection string → URI**.
   - Use the **Session pooler** URI (`port 5432`) for persistent FastAPI deployments on Render (IPv4-compatible, unlike some direct IPv6-only endpoints).
   - Standard `postgres://...` and `postgresql://...` URIs work directly—`backend/app/db/database.py` normalizes them to `postgresql+psycopg://...` and enables `pool_pre_ping=True`.
   - Append `?sslmode=require` if it is not already present.

---

## 2. Backend API — Render (Python / Docker)

1. Sign in to [render.com](https://render.com) and create a **New Web Service** connected to `YogiJankar/earthbound` (`main` branch).
2. Configure the service settings:
   - **Root Directory:** `backend`
   - **Runtime:** `Python 3` (or `Docker` to use `backend/Dockerfile`)
   - **Build Command:** `pip install -r requirements.txt` *(includes `psycopg[binary]` for Supabase PostgreSQL)*
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/v1/health`
   - *(Alternatively, deploy from `backend/render.yaml` with Root Directory set to `backend`.)*
3. Set **Environment Variables** in Render:
   | Variable | Value |
   | --- | --- |
   | `EARTHBOUND_ENV` | `production` *(blocks weak JWT secrets, disables dev admin seeding & proximity simulation)* |
   | `JWT_SECRET_KEY` | Generate a 48-byte secret: `python3 -c "import secrets; print(secrets.token_urlsafe(48))"` |
   | `DATABASE_URL` | Your Supabase **Session pooler** URI (with `?sslmode=require`) |
   | `CORS_ORIGINS` | `https://your-site.netlify.app,https://localhost,capacitor://localhost` *(update after Step 3 with your real Netlify URL; `https://localhost` is for Capacitor Android)* |
   | `FRONTEND_URL` | `https://your-site.netlify.app` |
   | `BACKEND_URL` | `https://earthbound-api.onrender.com` *(your real Render URL)* |
   | `AI_PROVIDER` | `disabled` *(until you configure a server-side AI key)* |
   | `PAYMENT_PROVIDER` | `disabled` *(stays sandbox until live Razorpay KYC + keys are approved)* |
   - Optional when ready: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SMTP_HOST`/`SMTP_USER`/`SMTP_PASSWORD`, `AI_API_KEY`, `PAYMENT_KEY_ID`/`PAYMENT_KEY_SECRET`.
4. After deploy completes, verify:
   ```bash
   curl https://YOUR-RENDER-URL.onrender.com/api/v1/health
   ```
   Confirm HTTP `200` with `"status": "ok"`.

> **First Production Admin Account:** Because `EARTHBOUND_ENV=production` intentionally skips seeding `admin@earthbound.dev`, register your real founder account normally in the app, then promote it once via Supabase SQL Editor:
> ```sql
> UPDATE users SET role = 'super_admin' WHERE email = 'you@yourdomain.com';
> ```

---

## 3. Frontend Web App & PWA — Netlify

1. Sign in to [app.netlify.com](https://app.netlify.com) and click **Add new site → Import an existing project** → select `YogiJankar/earthbound`.
2. Configure build settings (matches `frontend/netlify.toml`):
   - **Base directory:** `frontend`
   - **Build command:** `npm run build`
   - **Publish directory:** `frontend/dist` (or `dist` relative to base directory)
3. Set **Environment Variables** in Netlify:
   - `VITE_API_BASE_URL` = `https://YOUR-RENDER-URL.onrender.com/api/v1`
   - *(Optional)* `VITE_MAP_STYLE_URL` = `https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json`
   - **Never** add `JWT_SECRET_KEY`, `DATABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `AI_API_KEY`, or payment secrets to `VITE_*`.
4. Trigger a deploy and note your live `https://<site>.netlify.app` URL.
5. Go back to **Render → Environment**, set `CORS_ORIGINS` and `FRONTEND_URL` to include that exact Netlify URL, and redeploy Render if needed.

---

## 4. Rebuild Android APK/AAB with Live API

Once your Render backend and Netlify frontend are live:

```bash
# On your PC in C:\EARTHBOUND\frontend (or Linux equivalent)
# Set VITE_API_BASE_URL=https://YOUR-RENDER-URL.onrender.com/api/v1 in frontend/.env
npm run build

cd ../mobile
npx cap sync android
```

Then open `mobile/android` in Android Studio to generate your upload keystore and signed release `.aab` (`bundleRelease`) following [`docs/PLAY_STORE_CHECKLIST.md`](PLAY_STORE_CHECKLIST.md).

---

## 5. Pre-Launch Gate

- Replace `pilot_dev_seed` Mumbai candidate zones only after **in-person safety, accessibility, and permission audits**.
- Confirm `EARTHBOUND_ENV=production` is active and no dev accounts exist.
- Review [`docs/PRIVACY_POLICY.md`](PRIVACY_POLICY.md) with legal counsel (DPDP Act, children's privacy, advertising disclosures) and host it at a live public HTTPS URL.
