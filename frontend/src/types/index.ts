export interface Profile {
  username: string;
  display_name: string | null;
  avatar_key: string;
  preferred_language: string;
  city_name: string;
  interests: string[];
  profile_visibility: 'public' | 'team_only' | 'private';
  location_sharing_opt_in: boolean;
  approx_lat: number | null;
  approx_lng: number | null;
}

export interface Preferences {
  notify_mission_reminders: boolean;
  notify_treasure_drops: boolean;
  notify_team_invites: boolean;
  notify_events: boolean;
  notify_weekly_summary: boolean;
  reduced_motion_pref: boolean;
}

export interface PlayerStats {
  level: number;
  total_xp: number;
  missions_completed: number;
  discoveries_count: number;
  cities_explored: number;
  current_streak_days: number;
  longest_streak_days: number;
}

export interface User {
  id: string;
  email: string;
  role: string;
  email_verified: boolean;
  privacy_consent_at: string | null;
  created_at: string;
  profile: Profile;
  preferences: Preferences;
  stats: PlayerStats;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
  dev_verification_token?: string | null;
}

export interface WorldCity {
  id: string;
  slug: string;
  name: string;
  state_name: string | null;
  country_code: string;
  center_lat: number;
  center_lng: number;
  default_zoom: number;
  is_pilot_active: boolean;
}

export interface WorldLocation {
  id: string;
  zone_name: string;
  name: string;
  description: string | null;
  category: string;
  lat: number;
  lng: number;
  proximity_radius_m: number;
  safety_status: string;
  accessibility_notes: string | null;
  is_exclusion_zone: boolean;
  data_origin: string;
}

export interface Mission {
  id: string;
  title: string;
  description: string;
  category: string;
  difficulty: string;
  estimated_minutes: number;
  reward_xp: number;
  verification_method: string;
  safety_guidance: string;
  instructions: string;
  completion_conditions: string;
  status: string;
  is_sponsored: boolean;
  sponsor_name: string | null;
  is_daily: boolean;
  expires_at: string | null;
  data_origin: string;
  location: WorldLocation | null;
  distance_km: number | null;
  attempt_status: string | null;
}

export interface DashboardMissionCard {
  id: string;
  title: string;
  description: string;
  category: string;
  difficulty: string;
  estimated_minutes: number;
  reward_xp: number;
  zone_name: string;
  status: string;
  is_sponsored: boolean;
  sponsor_name: string | null;
  is_daily: boolean;
  data_origin: string;
  attempt_status: string | null;
}

export interface DashboardData {
  player: {
    username: string;
    avatar_key: string;
    city_name: string;
    email_verified: boolean;
    level: number;
    total_xp: number;
    xp_in_level: number;
    xp_for_next_level: number;
    missions_completed: number;
    missions_accepted: number;
    discoveries_count: number;
    cities_explored: number;
    current_streak_days: number;
    leaderboard_rank: number;
    total_registered_players: number;
  };
  daily_mission: DashboardMissionCard | null;
  sponsored_opportunity: DashboardMissionCard | null;
  nearby_missions: DashboardMissionCard[];
  treasures: Array<{
    id: string;
    title: string;
    clue_text: string;
    rarity: string;
    xp_reward: number;
    zone_name: string;
    status: string;
    data_origin: string;
  }>;
  achievements: Array<{
    id: string;
    slug: string;
    title: string;
    description: string;
    category: string;
    icon_key: string;
    xp_bonus: number;
    unlocked: boolean;
  }>;
  phase_notices: {
    events: string;
    teams: string;
    discoveries: string;
  };
}

export interface CommercialPackage {
  id: string;
  slug: string;
  name: string;
  starting_price_inr: number | null;
  is_custom_quote: boolean;
  is_illustrative_price: boolean;
  summary: string;
  benefits: string[];
}

export interface AdvertiserApplication {
  id: string;
  company_name: string;
  brand_name: string;
  business_category: string;
  contact_email: string;
  city_name: string;
  website_url: string | null;
  is_agency_applicant: boolean;
  package_slug: string | null;
  status: string;
  notes: string | null;
  created_at: string;
}

export interface HealthStatus {
  status: string;
  app: string;
  tagline: string;
  environment: string;
  phase: string;
  database: { connected: boolean; engine: string };
  integrations: Record<string, string>;
}

export interface ControlOverview {
  metrics: {
    total_players: number;
    verified_players: number;
    total_cities: number;
    candidate_locations: number;
    exclusion_zones: number;
    total_missions: number;
    mission_attempts: number;
    pending_advertiser_applications: number;
    approved_advertisers: number;
    pending_evidence_reviews?: number;
    flagged_attempts_count?: number;
    live_revenue_inr: number;
    revenue_note: string;
  };
  data_integrity_note: string;
  advertiser_applications: Array<{
    id: string;
    company_name: string;
    brand_name: string;
    business_category: string;
    contact_email: string;
    city_name: string;
    is_agency_applicant: boolean;
    package_slug: string | null;
    status: string;
    created_at: string;
  }>;
  flagged_attempts?: Array<{
    attempt_id: string;
    mission_id: string;
    user_id: string;
    status: string;
    risk_flags: string[];
  }>;
  recent_audit_logs: Array<{
    id: string;
    action: string;
    resource_type: string;
    resource_id: string | null;
    created_at: string;
  }>;
}

export interface MissionStageItem {
  id: string;
  stage_order: number;
  title: string;
  prompt_text: string;
  hint_text: string | null;
  verification_type: 'geo_proximity' | 'mcq' | 'text_answer' | 'qr' | 'image_evidence';
  requires_manual_review: boolean;
  config: {
    options?: string[];
    allowed_types?: string[];
    dev_demo_hint?: string;
  };
  submission: {
    status: string;
    distance_m: number | null;
    feedback: string | null;
    risk_flags: string[];
    submitted_at: string;
  } | null;
}

export interface MissionStagesPayload {
  mission_id: string;
  mission_title: string;
  reward_xp: number;
  high_value_notice: boolean;
  attempt: {
    id: string;
    status: string;
    safety_acknowledged: boolean;
    risk_flags: string[];
    accepted_at: string;
    completed_at: string | null;
  } | null;
  target_location: {
    name: string;
    zone_name: string;
    lat: number;
    lng: number;
    proximity_radius_m: number;
  } | null;
  stages: MissionStageItem[];
  dev_simulation_enabled: boolean;
}

export interface StageSubmitResult {
  stage_id: string;
  stage_status: string;
  feedback: string;
  distance_m: number | null;
  stage_risk_flags: string[];
  attempt_status: string;
  completed: boolean;
  xp_awarded: number;
  unlocked_achievements: Array<{ slug: string; title: string; xp_bonus: number }>;
  message: string;
}

export interface XpLedgerResponse {
  total_xp: number;
  level: number;
  transactions: Array<{
    id: string;
    amount: number;
    reason: string;
    reference_type: string | null;
    reference_id: string | null;
    created_at: string;
  }>;
}

export interface EvidenceQueueItem {
  id: string;
  attempt_id: string;
  mission_title: string;
  user_id: string;
  evidence_type: string;
  caption: string | null;
  sha256_hash: string | null;
  review_status: string;
  risk_flags: string[];
  created_at: string;
}

export interface TeamMember {
  username: string;
  avatar_key: string;
  team_role: string;
  level: number;
  total_xp: number;
}

export interface TeamSummary {
  id: string;
  name: string;
  description: string | null;
  city_name: string;
  is_public: boolean;
  invite_code: string | null;
  member_count: number;
  total_xp: number;
  missions_completed: number;
  is_member: boolean;
  members: TeamMember[];
}

export interface TeamInviteItem {
  id: string;
  team_id: string;
  team_name: string;
  inviter_username: string;
  created_at: string;
}

export interface TreasureItem {
  id: string;
  title: string;
  clue_text: string;
  rarity: string;
  xp_reward: number;
  zone_name: string;
  location_name: string;
  lat: number | null;
  lng: number | null;
  proximity_radius_m: number;
  requires_qr: boolean;
  dev_qr_demo: string | null;
  discovered: boolean;
  discovered_at: string | null;
  data_origin: string;
}

export interface TreasureInventoryResponse {
  discovered_count: number;
  total_count: number;
  dev_simulation_enabled: boolean;
  treasures: TreasureItem[];
}

export interface LeaderboardEntry {
  rank: number;
  user_id?: string;
  username?: string;
  name?: string;
  avatar_key?: string;
  city_name: string;
  level?: number;
  score_xp: number;
  member_count?: number;
  missions_completed: number;
  is_me?: boolean;
}

export interface LeaderboardResponse {
  scope: string;
  privacy_note?: string;
  entries: LeaderboardEntry[];
}

export interface EventItem {
  id: string;
  title: string;
  description: string;
  city_name: string;
  event_type: string;
  starts_at: string;
  ends_at: string;
  status: string;
  is_sponsored: boolean;
  participant_count: number;
  joined: boolean;
  data_origin: string;
}

export interface NotificationItem {
  id: string;
  category: string;
  title: string;
  body: string;
  read_at: string | null;
  created_at: string;
}

export interface NotificationsResponse {
  unread_count: number;
  notifications: NotificationItem[];
}

export interface BlockedUser {
  user_id: string;
  username: string;
  created_at: string;
}

export interface ReportQueueItem {
  id: string;
  target_type: string;
  target_id: string;
  reason: string;
  details: string | null;
  status: string;
  created_at: string;
}

export interface CampaignMetrics {
  impressions_measured: number;
  views_measured: number;
  starts_measured: number;
  verified_completions: number;
  qr_scans_verified: number;
  completion_rate_pct: number;
  cost_per_verified_completion_inr: number | null;
  budget_utilisation_pct: number;
}

export interface CampaignItem {
  id: string;
  name: string;
  brand_name: string;
  campaign_type: string;
  objective: string;
  target_city: string;
  target_zone: string;
  cta_label: string | null;
  landing_url: string | null;
  reward_xp: number;
  audience_suitability: string;
  duration_days: number;
  budget_inr: number;
  spend_inr: number;
  commission_rate_pct: number;
  agency_id: string | null;
  agency_client_id: string | null;
  status: string;
  admin_notes: string | null;
  created_at: string;
  metrics: CampaignMetrics;
}

export interface AgencyClientItem {
  id: string;
  brand_name: string;
  company_name: string;
  contact_email: string;
  city_name: string;
  created_at: string;
}

export interface AgencyWorkspace {
  agency: {
    id: string;
    legal_name: string;
    contact_email: string;
    commission_rate_pct: number;
    status: string;
  } | null;
  clients: AgencyClientItem[];
}

export interface InvoiceItem {
  id: string;
  invoice_number: string;
  campaign_name: string;
  subtotal_inr: number;
  tax_gst_inr: number;
  commission_inr: number;
  total_inr: number;
  is_sandbox: boolean;
  status: string;
  issued_at: string;
}

export interface ControlCampaignItem {
  id: string;
  name: string;
  brand_name: string;
  campaign_type: string;
  target_city: string;
  target_zone: string;
  budget_inr: number;
  spend_inr: number;
  status: string;
  commission_rate_pct: number;
  created_at: string;
}

export type AppRoute = 'dashboard' | 'explorer' | 'multiplayer' | 'profile' | 'business' | 'control';
