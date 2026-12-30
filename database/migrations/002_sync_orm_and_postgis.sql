-- =============================================================================
-- EARTHBOUND — Complete Phase 1–6 PostgreSQL + PostGIS Schema (ORM-synced)
-- Run in Supabase SQL Editor on a fresh database (replaces older 001 draft).
-- Generated directly from backend/app/db/models.py using SQLAlchemy PostgreSQL DDL.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS achievements (
	id VARCHAR(36) NOT NULL, 
	slug VARCHAR(64) NOT NULL, 
	title VARCHAR(120) NOT NULL, 
	description TEXT NOT NULL, 
	category VARCHAR(40) NOT NULL, 
	icon_key VARCHAR(40) NOT NULL, 
	xp_bonus INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (slug)
);

CREATE TABLE IF NOT EXISTS cities (
	id VARCHAR(36) NOT NULL, 
	slug VARCHAR(64) NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	state_name VARCHAR(100), 
	country_code VARCHAR(2) NOT NULL, 
	center_lat FLOAT NOT NULL, 
	center_lng FLOAT NOT NULL, 
	default_zoom FLOAT NOT NULL, 
	is_pilot_active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (slug)
);

CREATE TABLE IF NOT EXISTS commercial_packages (
	id VARCHAR(36) NOT NULL, 
	slug VARCHAR(64) NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	starting_price_inr INTEGER, 
	is_custom_quote BOOLEAN NOT NULL, 
	is_illustrative_price BOOLEAN NOT NULL, 
	summary TEXT NOT NULL, 
	benefits JSON NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (slug)
);

CREATE TABLE IF NOT EXISTS events (
	id VARCHAR(36) NOT NULL, 
	city_name VARCHAR(100) NOT NULL, 
	title VARCHAR(140) NOT NULL, 
	description TEXT NOT NULL, 
	event_type VARCHAR(40) NOT NULL, 
	starts_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	ends_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	is_sponsored BOOLEAN NOT NULL, 
	data_origin VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS mission_templates (
	id VARCHAR(36) NOT NULL, 
	slug VARCHAR(64) NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	verification_type VARCHAR(64) NOT NULL, 
	description TEXT NOT NULL, 
	config_schema JSON NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (slug)
);

CREATE TABLE IF NOT EXISTS users (
	id VARCHAR(36) NOT NULL, 
	email VARCHAR(255) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role VARCHAR(40) NOT NULL, 
	email_verified BOOLEAN NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	privacy_consent_at TIMESTAMP WITH TIME ZONE, 
	privacy_version VARCHAR(16) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	deleted_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON users (email);

CREATE TABLE IF NOT EXISTS advertisers (
	id VARCHAR(36) NOT NULL, 
	owner_user_id VARCHAR(36) NOT NULL, 
	company_name VARCHAR(160) NOT NULL, 
	brand_name VARCHAR(160) NOT NULL, 
	business_category VARCHAR(80) NOT NULL, 
	contact_email VARCHAR(255) NOT NULL, 
	city_name VARCHAR(100) NOT NULL, 
	website_url VARCHAR(255), 
	is_agency_applicant BOOLEAN NOT NULL, 
	package_slug VARCHAR(64), 
	status VARCHAR(32) NOT NULL, 
	notes TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_advertisers_owner_user_id ON advertisers (owner_user_id);

CREATE TABLE IF NOT EXISTS agencies (
	id VARCHAR(36) NOT NULL, 
	owner_user_id VARCHAR(36) NOT NULL, 
	legal_name VARCHAR(160) NOT NULL, 
	contact_email VARCHAR(255) NOT NULL, 
	commission_rate_pct FLOAT NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_agencies_owner_user_id ON agencies (owner_user_id);

CREATE TABLE IF NOT EXISTS audit_logs (
	id VARCHAR(36) NOT NULL, 
	actor_user_id VARCHAR(36), 
	action VARCHAR(80) NOT NULL, 
	resource_type VARCHAR(64) NOT NULL, 
	resource_id VARCHAR(64), 
	metadata_json JSON NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(actor_user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS auth_tokens (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	token_hash VARCHAR(128) NOT NULL, 
	token_type VARCHAR(32) NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	consumed_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_auth_tokens_user_id ON auth_tokens (user_id);
CREATE INDEX IF NOT EXISTS ix_auth_tokens_token_hash ON auth_tokens (token_hash);

CREATE TABLE IF NOT EXISTS event_participants (
	event_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	joined_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (event_id, user_id), 
	FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS locations (
	id VARCHAR(36) NOT NULL, 
	city_id VARCHAR(36) NOT NULL, 
	zone_name VARCHAR(100) NOT NULL, 
	name VARCHAR(140) NOT NULL, 
	description TEXT, 
	category VARCHAR(64) NOT NULL, 
	lat FLOAT NOT NULL, 
	lng FLOAT NOT NULL, 
	proximity_radius_m INTEGER NOT NULL, 
	safety_status VARCHAR(32) NOT NULL, 
	accessibility_notes TEXT, 
	is_exclusion_zone BOOLEAN NOT NULL, 
	data_origin VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(city_id) REFERENCES cities (id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS ix_locations_city_id ON locations (city_id);

CREATE TABLE IF NOT EXISTS notifications (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	category VARCHAR(40) NOT NULL, 
	title VARCHAR(140) NOT NULL, 
	body TEXT NOT NULL, 
	read_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_notifications_user_id ON notifications (user_id);

CREATE TABLE IF NOT EXISTS player_statistics (
	user_id VARCHAR(36) NOT NULL, 
	level INTEGER NOT NULL, 
	total_xp INTEGER NOT NULL, 
	missions_completed INTEGER NOT NULL, 
	discoveries_count INTEGER NOT NULL, 
	cities_explored INTEGER NOT NULL, 
	current_streak_days INTEGER NOT NULL, 
	longest_streak_days INTEGER NOT NULL, 
	risk_score FLOAT NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reports (
	id VARCHAR(36) NOT NULL, 
	reporter_user_id VARCHAR(36), 
	target_type VARCHAR(32) NOT NULL, 
	target_id VARCHAR(64) NOT NULL, 
	reason VARCHAR(120) NOT NULL, 
	details TEXT, 
	status VARCHAR(32) NOT NULL, 
	reviewed_by VARCHAR(36), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(reporter_user_id) REFERENCES users (id) ON DELETE SET NULL, 
	FOREIGN KEY(reviewed_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS teams (
	id VARCHAR(36) NOT NULL, 
	name VARCHAR(80) NOT NULL, 
	description VARCHAR(280), 
	city_name VARCHAR(100) NOT NULL, 
	owner_user_id VARCHAR(36) NOT NULL, 
	invite_code VARCHAR(16) NOT NULL, 
	is_public BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name), 
	FOREIGN KEY(owner_user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX IF NOT EXISTS ix_teams_invite_code ON teams (invite_code);

CREATE TABLE IF NOT EXISTS user_achievements (
	user_id VARCHAR(36) NOT NULL, 
	achievement_id VARCHAR(36) NOT NULL, 
	unlocked_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (user_id, achievement_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(achievement_id) REFERENCES achievements (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_blocks (
	blocker_user_id VARCHAR(36) NOT NULL, 
	blocked_user_id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (blocker_user_id, blocked_user_id), 
	FOREIGN KEY(blocker_user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(blocked_user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_preferences (
	user_id VARCHAR(36) NOT NULL, 
	notify_mission_reminders BOOLEAN NOT NULL, 
	notify_treasure_drops BOOLEAN NOT NULL, 
	notify_team_invites BOOLEAN NOT NULL, 
	notify_events BOOLEAN NOT NULL, 
	notify_weekly_summary BOOLEAN NOT NULL, 
	reduced_motion_pref BOOLEAN NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_profiles (
	user_id VARCHAR(36) NOT NULL, 
	username VARCHAR(64) NOT NULL, 
	display_name VARCHAR(100), 
	avatar_key VARCHAR(40) NOT NULL, 
	preferred_language VARCHAR(16) NOT NULL, 
	city_name VARCHAR(100) NOT NULL, 
	interests JSON NOT NULL, 
	profile_visibility VARCHAR(20) NOT NULL, 
	location_sharing_opt_in BOOLEAN NOT NULL, 
	approx_lat FLOAT, 
	approx_lng FLOAT, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX IF NOT EXISTS ix_user_profiles_username ON user_profiles (username);

CREATE TABLE IF NOT EXISTS xp_transactions (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	amount INTEGER NOT NULL, 
	reason VARCHAR(160) NOT NULL, 
	reference_type VARCHAR(40), 
	reference_id VARCHAR(36), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_xp_transactions_user_id ON xp_transactions (user_id);

CREATE TABLE IF NOT EXISTS agency_clients (
	id VARCHAR(36) NOT NULL, 
	agency_id VARCHAR(36) NOT NULL, 
	brand_name VARCHAR(140) NOT NULL, 
	company_name VARCHAR(160) NOT NULL, 
	contact_email VARCHAR(255) NOT NULL, 
	city_name VARCHAR(100) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(agency_id) REFERENCES agencies (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_agency_clients_agency_id ON agency_clients (agency_id);

CREATE TABLE IF NOT EXISTS missions (
	id VARCHAR(36) NOT NULL, 
	city_id VARCHAR(36) NOT NULL, 
	location_id VARCHAR(36), 
	title VARCHAR(160) NOT NULL, 
	description TEXT NOT NULL, 
	category VARCHAR(64) NOT NULL, 
	difficulty VARCHAR(24) NOT NULL, 
	estimated_minutes INTEGER NOT NULL, 
	reward_xp INTEGER NOT NULL, 
	verification_method VARCHAR(64) NOT NULL, 
	safety_guidance TEXT NOT NULL, 
	instructions TEXT NOT NULL, 
	completion_conditions TEXT NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	is_sponsored BOOLEAN NOT NULL, 
	sponsor_name VARCHAR(120), 
	is_daily BOOLEAN NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE, 
	data_origin VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(city_id) REFERENCES cities (id) ON DELETE RESTRICT, 
	FOREIGN KEY(location_id) REFERENCES locations (id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS ix_missions_category ON missions (category);
CREATE INDEX IF NOT EXISTS ix_missions_city_id ON missions (city_id);

CREATE TABLE IF NOT EXISTS team_invites (
	id VARCHAR(36) NOT NULL, 
	team_id VARCHAR(36) NOT NULL, 
	inviter_user_id VARCHAR(36) NOT NULL, 
	invitee_user_id VARCHAR(36) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(team_id) REFERENCES teams (id) ON DELETE CASCADE, 
	FOREIGN KEY(inviter_user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(invitee_user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_team_invites_invitee_user_id ON team_invites (invitee_user_id);
CREATE INDEX IF NOT EXISTS ix_team_invites_team_id ON team_invites (team_id);

CREATE TABLE IF NOT EXISTS team_memberships (
	team_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	team_role VARCHAR(20) NOT NULL, 
	joined_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (team_id, user_id), 
	FOREIGN KEY(team_id) REFERENCES teams (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS treasures (
	id VARCHAR(36) NOT NULL, 
	city_id VARCHAR(36) NOT NULL, 
	location_id VARCHAR(36), 
	title VARCHAR(140) NOT NULL, 
	clue_text TEXT NOT NULL, 
	rarity VARCHAR(32) NOT NULL, 
	xp_reward INTEGER NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	qr_token_hash VARCHAR(64), 
	dev_qr_demo VARCHAR(64), 
	data_origin VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(city_id) REFERENCES cities (id) ON DELETE RESTRICT, 
	FOREIGN KEY(location_id) REFERENCES locations (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS ai_generation_history (
	id VARCHAR(36) NOT NULL, 
	requested_by VARCHAR(36), 
	provider VARCHAR(48) NOT NULL, 
	model VARCHAR(80), 
	city_name VARCHAR(100) NOT NULL, 
	zone_name VARCHAR(100) NOT NULL, 
	prompt_params JSON NOT NULL, 
	generated_payload JSON NOT NULL, 
	safety_warnings JSON NOT NULL, 
	geo_valid BOOLEAN NOT NULL, 
	safety_status VARCHAR(32) NOT NULL, 
	approved_mission_id VARCHAR(36), 
	estimated_cost_usd FLOAT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(requested_by) REFERENCES users (id) ON DELETE SET NULL, 
	FOREIGN KEY(approved_mission_id) REFERENCES missions (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS campaigns (
	id VARCHAR(36) NOT NULL, 
	owner_user_id VARCHAR(36) NOT NULL, 
	advertiser_id VARCHAR(36), 
	agency_id VARCHAR(36), 
	agency_client_id VARCHAR(36), 
	name VARCHAR(160) NOT NULL, 
	brand_name VARCHAR(140) NOT NULL, 
	campaign_type VARCHAR(48) NOT NULL, 
	objective TEXT NOT NULL, 
	target_city VARCHAR(100) NOT NULL, 
	target_zone VARCHAR(100) NOT NULL, 
	cta_label VARCHAR(60), 
	landing_url VARCHAR(255), 
	reward_xp INTEGER NOT NULL, 
	audience_suitability VARCHAR(32) NOT NULL, 
	duration_days INTEGER NOT NULL, 
	budget_inr INTEGER NOT NULL, 
	spend_inr INTEGER NOT NULL, 
	commission_rate_pct FLOAT NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	terms_accepted BOOLEAN NOT NULL, 
	admin_notes TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(advertiser_id) REFERENCES advertisers (id) ON DELETE SET NULL, 
	FOREIGN KEY(agency_id) REFERENCES agencies (id) ON DELETE SET NULL, 
	FOREIGN KEY(agency_client_id) REFERENCES agency_clients (id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS ix_campaigns_agency_id ON campaigns (agency_id);
CREATE INDEX IF NOT EXISTS ix_campaigns_owner_user_id ON campaigns (owner_user_id);

CREATE TABLE IF NOT EXISTS geo_checkins (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	mission_id VARCHAR(36) NOT NULL, 
	check_lat FLOAT NOT NULL, 
	check_lng FLOAT NOT NULL, 
	distance_to_target_m FLOAT NOT NULL, 
	is_dev_simulated BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(mission_id) REFERENCES missions (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_geo_checkins_user_id ON geo_checkins (user_id);

CREATE TABLE IF NOT EXISTS mission_attempts (
	id VARCHAR(36) NOT NULL, 
	mission_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	accepted_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	submitted_at TIMESTAMP WITH TIME ZONE, 
	completed_at TIMESTAMP WITH TIME ZONE, 
	safety_acknowledged BOOLEAN NOT NULL, 
	risk_flags JSON NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_mission_user_attempt UNIQUE (mission_id, user_id), 
	FOREIGN KEY(mission_id) REFERENCES missions (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_mission_attempts_mission_id ON mission_attempts (mission_id);
CREATE INDEX IF NOT EXISTS ix_mission_attempts_user_id ON mission_attempts (user_id);

CREATE TABLE IF NOT EXISTS mission_stages (
	id VARCHAR(36) NOT NULL, 
	mission_id VARCHAR(36) NOT NULL, 
	stage_order INTEGER NOT NULL, 
	title VARCHAR(140) NOT NULL, 
	prompt_text TEXT NOT NULL, 
	hint_text TEXT, 
	verification_type VARCHAR(40) NOT NULL, 
	config_json JSON NOT NULL, 
	requires_manual_review BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_mission_stage_order UNIQUE (mission_id, stage_order), 
	FOREIGN KEY(mission_id) REFERENCES missions (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_mission_stages_mission_id ON mission_stages (mission_id);

CREATE TABLE IF NOT EXISTS treasure_discoveries (
	id VARCHAR(36) NOT NULL, 
	treasure_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	discovered_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_treasure_user_discovery UNIQUE (treasure_id, user_id), 
	FOREIGN KEY(treasure_id) REFERENCES treasures (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_treasure_discoveries_user_id ON treasure_discoveries (user_id);
CREATE INDEX IF NOT EXISTS ix_treasure_discoveries_treasure_id ON treasure_discoveries (treasure_id);

CREATE TABLE IF NOT EXISTS campaign_metric_events (
	id VARCHAR(36) NOT NULL, 
	campaign_id VARCHAR(36) NOT NULL, 
	event_type VARCHAR(32) NOT NULL, 
	metric_kind VARCHAR(20) NOT NULL, 
	zone_name VARCHAR(100) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_campaign_metric_events_campaign_id ON campaign_metric_events (campaign_id);

CREATE TABLE IF NOT EXISTS evidence (
	id VARCHAR(36) NOT NULL, 
	attempt_id VARCHAR(36) NOT NULL, 
	stage_id VARCHAR(36), 
	user_id VARCHAR(36) NOT NULL, 
	evidence_type VARCHAR(32) NOT NULL, 
	payload_ref TEXT NOT NULL, 
	caption VARCHAR(280), 
	sha256_hash VARCHAR(64), 
	review_status VARCHAR(32) NOT NULL, 
	reviewed_by VARCHAR(36), 
	review_notes TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(attempt_id) REFERENCES mission_attempts (id) ON DELETE CASCADE, 
	FOREIGN KEY(stage_id) REFERENCES mission_stages (id) ON DELETE SET NULL, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(reviewed_by) REFERENCES users (id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS ix_evidence_sha256_hash ON evidence (sha256_hash);
CREATE INDEX IF NOT EXISTS ix_evidence_attempt_id ON evidence (attempt_id);
CREATE INDEX IF NOT EXISTS ix_evidence_user_id ON evidence (user_id);

CREATE TABLE IF NOT EXISTS mission_completions (
	id VARCHAR(36) NOT NULL, 
	attempt_id VARCHAR(36) NOT NULL, 
	mission_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	xp_awarded INTEGER NOT NULL, 
	verified_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (attempt_id), 
	FOREIGN KEY(attempt_id) REFERENCES mission_attempts (id) ON DELETE CASCADE, 
	FOREIGN KEY(mission_id) REFERENCES missions (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_mission_completions_mission_id ON mission_completions (mission_id);
CREATE INDEX IF NOT EXISTS ix_mission_completions_user_id ON mission_completions (user_id);

CREATE TABLE IF NOT EXISTS payments (
	id VARCHAR(36) NOT NULL, 
	campaign_id VARCHAR(36) NOT NULL, 
	owner_user_id VARCHAR(36) NOT NULL, 
	provider VARCHAR(40) NOT NULL, 
	provider_ref VARCHAR(80) NOT NULL, 
	amount_inr INTEGER NOT NULL, 
	is_sandbox BOOLEAN NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE, 
	FOREIGN KEY(owner_user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_payments_campaign_id ON payments (campaign_id);
CREATE INDEX IF NOT EXISTS ix_payments_owner_user_id ON payments (owner_user_id);

CREATE TABLE IF NOT EXISTS stage_submissions (
	id VARCHAR(36) NOT NULL, 
	attempt_id VARCHAR(36) NOT NULL, 
	stage_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	distance_m FLOAT, 
	feedback TEXT, 
	risk_flags JSON NOT NULL, 
	submitted_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_attempt_stage_submission UNIQUE (attempt_id, stage_id), 
	FOREIGN KEY(attempt_id) REFERENCES mission_attempts (id) ON DELETE CASCADE, 
	FOREIGN KEY(stage_id) REFERENCES mission_stages (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_stage_submissions_stage_id ON stage_submissions (stage_id);
CREATE INDEX IF NOT EXISTS ix_stage_submissions_user_id ON stage_submissions (user_id);
CREATE INDEX IF NOT EXISTS ix_stage_submissions_attempt_id ON stage_submissions (attempt_id);

CREATE TABLE IF NOT EXISTS invoices (
	id VARCHAR(36) NOT NULL, 
	campaign_id VARCHAR(36) NOT NULL, 
	payment_id VARCHAR(36), 
	owner_user_id VARCHAR(36) NOT NULL, 
	invoice_number VARCHAR(40) NOT NULL, 
	subtotal_inr INTEGER NOT NULL, 
	tax_gst_inr INTEGER NOT NULL, 
	commission_inr INTEGER NOT NULL, 
	total_inr INTEGER NOT NULL, 
	is_sandbox BOOLEAN NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	issued_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE, 
	FOREIGN KEY(payment_id) REFERENCES payments (id) ON DELETE SET NULL, 
	FOREIGN KEY(owner_user_id) REFERENCES users (id) ON DELETE CASCADE, 
	UNIQUE (invoice_number)
);
CREATE INDEX IF NOT EXISTS ix_invoices_campaign_id ON invoices (campaign_id);
CREATE INDEX IF NOT EXISTS ix_invoices_owner_user_id ON invoices (owner_user_id);

-- PostGIS spatial helper index on locations (optional geometry column)
-- Keep FastAPI ORM lat/lng columns intact; add generated geography point for spatial queries:
ALTER TABLE locations ADD COLUMN IF NOT EXISTS geo_point geography(Point, 4326)
  GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(lng, lat), 4326)::geography) STORED;
CREATE INDEX IF NOT EXISTS idx_locations_geo_point ON locations USING GIST (geo_point);

-- Supabase PostgREST safety: enable RLS with no anon policies so all traffic
-- must go through the authenticated FastAPI backend (service/postgres role).
ALTER TABLE achievements ENABLE ROW LEVEL SECURITY;
ALTER TABLE cities ENABLE ROW LEVEL SECURITY;
ALTER TABLE commercial_packages ENABLE ROW LEVEL SECURITY;
ALTER TABLE events ENABLE ROW LEVEL SECURITY;
ALTER TABLE mission_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE advertisers ENABLE ROW LEVEL SECURITY;
ALTER TABLE agencies ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE auth_tokens ENABLE ROW LEVEL SECURITY;
ALTER TABLE event_participants ENABLE ROW LEVEL SECURITY;
ALTER TABLE locations ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE player_statistics ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE teams ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_achievements ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_blocks ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE xp_transactions ENABLE ROW LEVEL SECURITY;
ALTER TABLE agency_clients ENABLE ROW LEVEL SECURITY;
ALTER TABLE missions ENABLE ROW LEVEL SECURITY;
ALTER TABLE team_invites ENABLE ROW LEVEL SECURITY;
ALTER TABLE team_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE treasures ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_generation_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE campaigns ENABLE ROW LEVEL SECURITY;
ALTER TABLE geo_checkins ENABLE ROW LEVEL SECURITY;
ALTER TABLE mission_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE mission_stages ENABLE ROW LEVEL SECURITY;
ALTER TABLE treasure_discoveries ENABLE ROW LEVEL SECURITY;
ALTER TABLE campaign_metric_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE mission_completions ENABLE ROW LEVEL SECURITY;
ALTER TABLE payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE stage_submissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
