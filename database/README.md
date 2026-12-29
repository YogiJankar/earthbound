# EARTHBOUND Database Schema

This directory holds the production **PostgreSQL + PostGIS** schema designed for **Supabase**.

- `migrations/001_initial_postgis_schema.sql`: Complete normalized schema covering users, RBAC roles, geospatial cities/locations/exclusion zones, missions, attempts, XP transactions, achievements, treasures, teams, events, advertisers, agencies, campaigns, billing, invoices, moderation reports, audit logs, AI generation history, and Row-Level Security (RLS) policies.

## Local Development Fallback

When `DATABASE_URL` is not pointed at PostgreSQL/Supabase, the FastAPI backend (`backend/app/db/database.py`) automatically uses a lightweight local SQLite database (`backend/earthbound_dev.db`) mirroring the same Phase 1 entities so developers on modest Windows/Linux PCs can run EARTHBOUND immediately with zero local database installation.

## Switching to Supabase (PostgreSQL + PostGIS)

1. Create a Supabase project and enable the `postgis` extension.
2. Run `migrations/001_initial_postgis_schema.sql` in the Supabase SQL Editor (or via `psql`).
3. Set `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` in `backend/.env`.
4. Install `psycopg[binary]` in `backend/.venv`.
