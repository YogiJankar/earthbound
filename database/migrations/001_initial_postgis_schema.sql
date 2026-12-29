-- =============================================================================
-- EARTHBOUND — Initial PostgreSQL + PostGIS Schema (Supabase Compatible)
-- Migration: 001_initial_postgis_schema.sql
-- Covers: Auth/Profiles, RBAC, Geospatial Locations & Exclusion Zones,
--         Missions & Attempts, XP/Achievements, Treasures, Teams, Events,
--         Advertisers/Agencies/Campaigns, Billing/Payments, Moderation,
--         Audit Logs, and AI Generation History with RLS policies.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "postgis";

-- ---------- ENUMS ----------
CREATE TYPE user_role AS ENUM (
  'player',
  'advertiser',
  'agency',
  'super_admin',
  'platform_admin',
  'mission_manager',
  'content_moderator',
  'advertiser_manager',
  'finance_manager',
  'customer_support',
  'analyst'
);

CREATE TYPE approval_status AS ENUM (
  'draft',
  'pending_review',
  'candidate_review',
  'approved',
  'rejected',
  'paused',
  'archived'
);

CREATE TYPE mission_difficulty AS ENUM ('easy', 'medium', 'hard', 'expert');
CREATE TYPE treasure_rarity AS ENUM ('common', 'rare', 'epic', 'legendary', 'special_edition');

-- ---------- USERS & PROFILES ----------
CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  role user_role NOT NULL DEFAULT 'player',
  email_verified BOOLEAN NOT NULL DEFAULT FALSE,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  privacy_consent_at TIMESTAMPTZ,
  privacy_version TEXT NOT NULL DEFAULT '1.0',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  deleted_at TIMESTAMPTZ
);

CREATE TABLE user_profiles (
  user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  username TEXT UNIQUE NOT NULL,
  display_name TEXT,
  avatar_key TEXT NOT NULL DEFAULT 'compass',
  preferred_language TEXT NOT NULL DEFAULT 'en',
  city_name TEXT NOT NULL DEFAULT 'Mumbai',
  interests JSONB NOT NULL DEFAULT '[]'::jsonb,
  profile_visibility TEXT NOT NULL DEFAULT 'public' CHECK (profile_visibility IN ('public', 'team_only', 'private')),
  location_sharing_opt_in BOOLEAN NOT NULL DEFAULT FALSE,
  approx_location GEOGRAPHY(POINT, 4326),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE user_preferences (
  user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  notify_mission_reminders BOOLEAN NOT NULL DEFAULT TRUE,
  notify_treasure_drops BOOLEAN NOT NULL DEFAULT TRUE,
  notify_team_invites BOOLEAN NOT NULL DEFAULT TRUE,
  notify_events BOOLEAN NOT NULL DEFAULT TRUE,
  notify_weekly_summary BOOLEAN NOT NULL DEFAULT FALSE,
  reduced_motion_pref BOOLEAN NOT NULL DEFAULT FALSE,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE player_statistics (
  user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  level INTEGER NOT NULL DEFAULT 1 CHECK (level >= 1),
  total_xp INTEGER NOT NULL DEFAULT 0 CHECK (total_xp >= 0),
  missions_completed INTEGER NOT NULL DEFAULT 0 CHECK (missions_completed >= 0),
  discoveries_count INTEGER NOT NULL DEFAULT 0 CHECK (discoveries_count >= 0),
  cities_explored INTEGER NOT NULL DEFAULT 0 CHECK (cities_explored >= 0),
  current_streak_days INTEGER NOT NULL DEFAULT 0 CHECK (current_streak_days >= 0),
  longest_streak_days INTEGER NOT NULL DEFAULT 0 CHECK (longest_streak_days >= 0),
  risk_score NUMERIC(5,2) NOT NULL DEFAULT 0.00,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE auth_tokens (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  token_hash TEXT NOT NULL,
  token_type TEXT NOT NULL CHECK (token_type IN ('refresh', 'email_verify', 'password_reset')),
  expires_at TIMESTAMPTZ NOT NULL,
  consumed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_auth_tokens_hash ON auth_tokens(token_hash);

-- ---------- CITIES, ZONES, LOCATIONS & SAFETY ----------
CREATE TABLE cities (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  state_name TEXT,
  country_code CHAR(2) NOT NULL DEFAULT 'IN',
  center_point GEOGRAPHY(POINT, 4326) NOT NULL,
  default_zoom NUMERIC(4,2) NOT NULL DEFAULT 11.5,
  is_pilot_active BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE locations (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  city_id UUID NOT NULL REFERENCES cities(id) ON DELETE RESTRICT,
  zone_name TEXT NOT NULL,
  name TEXT NOT NULL,
  description TEXT,
  category TEXT NOT NULL,
  geom GEOGRAPHY(POINT, 4326) NOT NULL,
  boundary GEOGRAPHY(POLYGON, 4326),
  proximity_radius_m INTEGER NOT NULL DEFAULT 100 CHECK (proximity_radius_m BETWEEN 20 AND 1000),
  safety_status approval_status NOT NULL DEFAULT 'candidate_review',
  accessibility_notes TEXT,
  is_exclusion_zone BOOLEAN NOT NULL DEFAULT FALSE,
  data_origin TEXT NOT NULL DEFAULT 'pilot_dev_seed' CHECK (data_origin IN ('verified_production', 'pilot_dev_seed', 'test')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_locations_geom ON locations USING GIST(geom);
CREATE INDEX idx_locations_city ON locations(city_id);

-- ---------- MISSIONS & PROGRESSION ----------
CREATE TABLE mission_templates (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  verification_type TEXT NOT NULL,
  config_schema JSONB NOT NULL DEFAULT '{}'::jsonb,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE missions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  city_id UUID NOT NULL REFERENCES cities(id) ON DELETE RESTRICT,
  location_id UUID REFERENCES locations(id) ON DELETE SET NULL,
  template_id UUID REFERENCES mission_templates(id) ON DELETE SET NULL,
  title TEXT NOT NULL,
  description TEXT NOT NULL,
  category TEXT NOT NULL,
  difficulty mission_difficulty NOT NULL DEFAULT 'easy',
  estimated_minutes INTEGER NOT NULL DEFAULT 20,
  reward_xp INTEGER NOT NULL DEFAULT 100 CHECK (reward_xp >= 0),
  verification_method TEXT NOT NULL DEFAULT 'gps_plus_clue',
  safety_guidance TEXT NOT NULL,
  completion_conditions JSONB NOT NULL DEFAULT '{}'::jsonb,
  status approval_status NOT NULL DEFAULT 'pending_review',
  is_sponsored BOOLEAN NOT NULL DEFAULT FALSE,
  sponsor_name TEXT,
  is_daily BOOLEAN NOT NULL DEFAULT FALSE,
  starts_at TIMESTAMPTZ,
  expires_at TIMESTAMPTZ,
  data_origin TEXT NOT NULL DEFAULT 'pilot_dev_seed' CHECK (data_origin IN ('verified_production', 'pilot_dev_seed', 'test')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_missions_city_status ON missions(city_id, status);

CREATE TABLE mission_stages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mission_id UUID NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
  stage_order INTEGER NOT NULL,
  title TEXT NOT NULL,
  prompt_text TEXT NOT NULL,
  hint_text TEXT,
  verification_type TEXT NOT NULL,
  UNIQUE (mission_id, stage_order)
);

CREATE TABLE mission_attempts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  mission_id UUID NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  status TEXT NOT NULL CHECK (status IN ('accepted', 'in_progress', 'submitted', 'verified', 'rejected', 'abandoned')),
  accepted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  submitted_at TIMESTAMPTZ,
  completed_at TIMESTAMPTZ,
  risk_flags JSONB NOT NULL DEFAULT '[]'::jsonb
);
CREATE INDEX idx_mission_attempts_user ON mission_attempts(user_id, status);

CREATE TABLE mission_completions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  attempt_id UUID UNIQUE NOT NULL REFERENCES mission_attempts(id) ON DELETE CASCADE,
  mission_id UUID NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  xp_awarded INTEGER NOT NULL DEFAULT 0,
  verified_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE evidence (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  attempt_id UUID NOT NULL REFERENCES mission_attempts(id) ON DELETE CASCADE,
  evidence_type TEXT NOT NULL CHECK (evidence_type IN ('qr', 'image', 'text', 'mcq', 'geo_checkpoint')),
  payload_ref TEXT NOT NULL,
  sha256_hash TEXT,
  review_status approval_status NOT NULL DEFAULT 'pending_review',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE xp_transactions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  amount INTEGER NOT NULL,
  reason TEXT NOT NULL,
  reference_type TEXT,
  reference_id UUID,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE achievements (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug TEXT UNIQUE NOT NULL,
  title TEXT NOT NULL,
  description TEXT NOT NULL,
  category TEXT NOT NULL,
  icon_key TEXT NOT NULL,
  xp_bonus INTEGER NOT NULL DEFAULT 0,
  criteria JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE user_achievements (
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  achievement_id UUID NOT NULL REFERENCES achievements(id) ON DELETE CASCADE,
  unlocked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (user_id, achievement_id)
);

-- ---------- TREASURES, TEAMS & EVENTS ----------
CREATE TABLE treasures (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  city_id UUID NOT NULL REFERENCES cities(id) ON DELETE RESTRICT,
  location_id UUID REFERENCES locations(id) ON DELETE SET NULL,
  title TEXT NOT NULL,
  clue_text TEXT NOT NULL,
  rarity treasure_rarity NOT NULL DEFAULT 'common',
  xp_reward INTEGER NOT NULL DEFAULT 50,
  qr_token_hash TEXT,
  status approval_status NOT NULL DEFAULT 'candidate_review',
  expires_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE treasure_discoveries (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  treasure_id UUID NOT NULL REFERENCES treasures(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  discovered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (treasure_id, user_id)
);

CREATE TABLE teams (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT UNIQUE NOT NULL,
  city_id UUID REFERENCES cities(id) ON DELETE SET NULL,
  owner_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  is_public BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE team_memberships (
  team_id UUID NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  team_role TEXT NOT NULL DEFAULT 'member' CHECK (team_role IN ('owner', 'captain', 'member')),
  joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (team_id, user_id)
);

CREATE TABLE events (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  city_id UUID REFERENCES cities(id) ON DELETE SET NULL,
  title TEXT NOT NULL,
  description TEXT NOT NULL,
  event_type TEXT NOT NULL,
  starts_at TIMESTAMPTZ NOT NULL,
  ends_at TIMESTAMPTZ NOT NULL,
  status approval_status NOT NULL DEFAULT 'draft',
  is_sponsored BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ---------- COMMERCIAL: ADVERTISERS, AGENCIES, CAMPAIGNS & BILLING ----------
CREATE TABLE agencies (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  legal_name TEXT NOT NULL,
  contact_email TEXT NOT NULL,
  commission_rate_pct NUMERIC(5,2) NOT NULL DEFAULT 15.00,
  status approval_status NOT NULL DEFAULT 'pending_review',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE advertisers (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  company_name TEXT NOT NULL,
  brand_name TEXT NOT NULL,
  business_category TEXT NOT NULL,
  contact_email TEXT NOT NULL,
  city_name TEXT NOT NULL,
  website_url TEXT,
  is_agency_applicant BOOLEAN NOT NULL DEFAULT FALSE,
  status approval_status NOT NULL DEFAULT 'pending_review',
  notes TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE agency_clients (
  agency_id UUID NOT NULL REFERENCES agencies(id) ON DELETE CASCADE,
  advertiser_id UUID NOT NULL REFERENCES advertisers(id) ON DELETE CASCADE,
  assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (agency_id, advertiser_id)
);

CREATE TABLE brands (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  advertiser_id UUID NOT NULL REFERENCES advertisers(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  logo_url TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE commercial_packages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  slug TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  starting_price_inr NUMERIC(12,2),
  is_custom_quote BOOLEAN NOT NULL DEFAULT FALSE,
  is_illustrative_price BOOLEAN NOT NULL DEFAULT TRUE,
  benefits JSONB NOT NULL DEFAULT '[]'::jsonb,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE campaigns (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  advertiser_id UUID NOT NULL REFERENCES advertisers(id) ON DELETE CASCADE,
  brand_id UUID REFERENCES brands(id) ON DELETE SET NULL,
  agency_id UUID REFERENCES agencies(id) ON DELETE SET NULL,
  city_id UUID REFERENCES cities(id) ON DELETE SET NULL,
  name TEXT NOT NULL,
  objective TEXT NOT NULL,
  budget_inr NUMERIC(12,2) NOT NULL DEFAULT 0,
  status approval_status NOT NULL DEFAULT 'draft',
  starts_at TIMESTAMPTZ,
  ends_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE campaign_creatives (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  campaign_id UUID NOT NULL REFERENCES campaigns(id) ON DELETE CASCADE,
  creative_type TEXT NOT NULL,
  asset_url TEXT NOT NULL,
  cta_label TEXT,
  landing_url TEXT,
  review_status approval_status NOT NULL DEFAULT 'pending_review',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE payments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  campaign_id UUID NOT NULL REFERENCES campaigns(id) ON DELETE RESTRICT,
  provider TEXT NOT NULL DEFAULT 'sandbox',
  provider_ref TEXT,
  amount_inr NUMERIC(12,2) NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('pending', 'authorized', 'paid', 'failed', 'refunded')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE invoices (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  campaign_id UUID NOT NULL REFERENCES campaigns(id) ON DELETE RESTRICT,
  invoice_number TEXT UNIQUE NOT NULL,
  subtotal_inr NUMERIC(12,2) NOT NULL,
  tax_inr NUMERIC(12,2) NOT NULL DEFAULT 0,
  total_inr NUMERIC(12,2) NOT NULL,
  status TEXT NOT NULL DEFAULT 'draft',
  issued_at TIMESTAMPTZ
);

-- ---------- MODERATION, NOTIFICATIONS, AUDIT & AI ----------
CREATE TABLE reports (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  reporter_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  target_type TEXT NOT NULL,
  target_id UUID NOT NULL,
  reason TEXT NOT NULL,
  status approval_status NOT NULL DEFAULT 'pending_review',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE notifications (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  category TEXT NOT NULL,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  read_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE audit_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  actor_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  action TEXT NOT NULL,
  resource_type TEXT NOT NULL,
  resource_id TEXT,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ai_generation_history (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  requested_by UUID REFERENCES users(id) ON DELETE SET NULL,
  provider TEXT NOT NULL,
  model TEXT,
  city_name TEXT NOT NULL,
  prompt_params JSONB NOT NULL,
  generated_payload JSONB,
  safety_status approval_status NOT NULL DEFAULT 'pending_review',
  estimated_cost_usd NUMERIC(10,4) DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ---------- ROW LEVEL SECURITY (Supabase / PostgreSQL) ----------
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE player_statistics ENABLE ROW LEVEL SECURITY;
ALTER TABLE mission_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE advertisers ENABLE ROW LEVEL SECURITY;
ALTER TABLE campaigns ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;

-- Players can read/update only their own private preferences & attempts
CREATE POLICY preferences_self_rw ON user_preferences
  USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

CREATE POLICY attempts_self_rw ON mission_attempts
  USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

CREATE POLICY notifications_self_read ON notifications
  FOR SELECT USING (auth.uid() = user_id);

-- Advertisers can only access their own advertiser organization records
CREATE POLICY advertisers_owner_rw ON advertisers
  USING (auth.uid() = owner_user_id) WITH CHECK (auth.uid() = owner_user_id);

-- Public profiles honor visibility setting
CREATE POLICY profiles_visibility_read ON user_profiles
  FOR SELECT USING (profile_visibility = 'public' OR auth.uid() = user_id);
