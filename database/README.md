# EARTHBOUND Database Schema

This directory holds the production **PostgreSQL + PostGIS** schema designed for **Supabase**.

- `migrations/002_sync_orm_and_postgis.sql`: **Active production schema** (38 tables) generated directly from `backend/app/db/models.py` for PostgreSQL + PostGIS, including the generated `locations.geo_point` GiST index and RLS enabled across all tables.
- `migrations/001_initial_postgis_schema.sql`: Earlier Phase 1 draft kept for historical reference only.

## Local Development Fallback

When `DATABASE_URL` is not pointed at PostgreSQL/Supabase, the FastAPI backend (`backend/app/db/database.py`) automatically uses a lightweight local SQLite database (`backend/earthbound_dev.db`) mirroring the same entities so developers on modest Windows/Linux PCs can run EARTHBOUND immediately with zero local database installation.

## Switching to Supabase (PostgreSQL + PostGIS)

1. Create a Supabase project (Mumbai / `ap-south-1` recommended for the Mumbai pilot).
2. Run `migrations/002_sync_orm_and_postgis.sql` in the Supabase SQL Editor (enables `postgis` automatically).
3. Set `DATABASE_URL` (Session pooler URI with `?sslmode=require`; `postgres://` and `postgresql://` are auto-normalized to `postgresql+psycopg://`), `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` in `backend/.env` or Render.
4. `psycopg[binary]` is already listed in `backend/requirements.txt`.
