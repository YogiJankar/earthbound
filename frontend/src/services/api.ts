import type {
  AdvertiserApplication,
  AgencyWorkspace,
  AuthResponse,
  BlockedUser,
  CampaignItem,
  CommercialPackage,
  ControlCampaignItem,
  ControlOverview,
  DashboardData,
  EventItem,
  EvidenceQueueItem,
  HealthStatus,
  InvoiceItem,
  LeaderboardResponse,
  Mission,
  MissionStagesPayload,
  NotificationsResponse,
  Preferences,
  Profile,
  ReportQueueItem,
  StageSubmitResult,
  TeamInviteItem,
  TeamSummary,
  TreasureInventoryResponse,
  User,
  WorldCity,
  WorldLocation,
  XpLedgerResponse,
} from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';
const TOKEN_KEY = 'earthbound_access_token';

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setStoredToken(token: string | null): void {
  try {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
  } catch {
    // ignore storage errors
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  } catch {
    throw new ApiError('Cannot reach the EARTHBOUND API server. Ensure the backend is running on port 8000.', 0);
  }

  const text = await res.text();
  let data: any = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = null;
  }

  if (!res.ok) {
    const detail =
      typeof data?.detail === 'string'
        ? data.detail
        : Array.isArray(data?.detail)
          ? data.detail.map((d: any) => d.msg).join(', ')
          : `Request failed (${res.status})`;
    throw new ApiError(detail, res.status);
  }
  return data as T;
}

export const api = {
  health: () => request<HealthStatus>('/health'),

  register: (payload: {
    email: string;
    password: string;
    username: string;
    avatar_key: string;
    preferred_language: string;
    city_name: string;
    interests: string[];
    privacy_consent: boolean;
  }) => request<AuthResponse>('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),

  login: (email: string, password: string) =>
    request<AuthResponse>('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),

  logout: () => request<{ message: string }>('/auth/logout', { method: 'POST' }),
  me: () => request<User>('/auth/me'),
  verifyEmail: (token: string) =>
    request<{ message: string; email_verified: boolean }>('/auth/verify-email', {
      method: 'POST',
      body: JSON.stringify({ token }),
    }),
  forgotPassword: (email: string) =>
    request<{ message: string; dev_reset_token?: string }>('/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ email }),
    }),
  resetPassword: (token: string, new_password: string) =>
    request<{ message: string }>('/auth/reset-password', {
      method: 'POST',
      body: JSON.stringify({ token, new_password }),
    }),
  deleteAccount: (confirm_text: string, password?: string) =>
    request<{ message: string }>('/auth/me', {
      method: 'DELETE',
      body: JSON.stringify({ confirm_text, password }),
    }),

  dashboard: () => request<DashboardData>('/players/dashboard'),
  updateProfile: (payload: Partial<Profile>) =>
    request<Profile>('/players/profile', { method: 'PATCH', body: JSON.stringify(payload) }),
  updatePreferences: (payload: Partial<Preferences>) =>
    request<Preferences>('/players/preferences', { method: 'PATCH', body: JSON.stringify(payload) }),

  cities: () => request<WorldCity[]>('/world/cities'),
  locations: (citySlug = 'mumbai') => request<WorldLocation[]>(`/world/locations?city_slug=${encodeURIComponent(citySlug)}`),

  missions: (params?: { category?: string; difficulty?: string; sponsored_only?: boolean; search?: string; lat?: number; lng?: number }) => {
    const qs = new URLSearchParams();
    if (params?.category && params.category !== 'all') qs.set('category', params.category);
    if (params?.difficulty && params.difficulty !== 'all') qs.set('difficulty', params.difficulty);
    if (params?.sponsored_only) qs.set('sponsored_only', 'true');
    if (params?.search) qs.set('search', params.search);
    if (params?.lat !== undefined) qs.set('lat', String(params.lat));
    if (params?.lng !== undefined) qs.set('lng', String(params.lng));
    const q = qs.toString();
    return request<Mission[]>(`/missions${q ? `?${q}` : ''}`);
  },
  acceptMission: (missionId: string) =>
    request<{
      message: string;
      attempt_id: string;
      status: string;
      unlocked_achievements?: Array<{ slug: string; title: string; xp_bonus: number }>;
    }>(`/missions/${encodeURIComponent(missionId)}/accept`, {
      method: 'POST',
    }),
  missionStages: (missionId: string) =>
    request<MissionStagesPayload>(`/missions/${encodeURIComponent(missionId)}/stages`),
  acknowledgeSafety: (missionId: string) =>
    request<{ safety_acknowledged: boolean; unlocked_achievements: Array<{ slug: string; title: string; xp_bonus: number }> }>(
      `/missions/${encodeURIComponent(missionId)}/acknowledge-safety`,
      { method: 'POST' }
    ),
  submitStage: (
    missionId: string,
    stageId: string,
    payload: {
      lat?: number;
      lng?: number;
      is_dev_simulated?: boolean;
      answer?: string;
      qr_code?: string;
      image_data_url?: string;
      caption?: string;
    }
  ) =>
    request<StageSubmitResult>(
      `/missions/${encodeURIComponent(missionId)}/stages/${encodeURIComponent(stageId)}/submit`,
      { method: 'POST', body: JSON.stringify(payload) }
    ),
  xpLedger: () => request<XpLedgerResponse>('/players/xp-ledger'),

  // Phase 3: Teams, Treasures, Leaderboards, Events, Social
  teams: () => request<{ teams: TeamSummary[]; pending_invites: TeamInviteItem[] }>('/teams'),
  createTeam: (payload: { name: string; description?: string; city_name: string; is_public: boolean }) =>
    request<TeamSummary>('/teams', { method: 'POST', body: JSON.stringify(payload) }),
  joinTeam: (teamId: string) => request<TeamSummary>(`/teams/${encodeURIComponent(teamId)}/join`, { method: 'POST' }),
  joinTeamByCode: (invite_code: string) =>
    request<TeamSummary>('/teams/join-by-code', { method: 'POST', body: JSON.stringify({ invite_code }) }),
  leaveTeam: (teamId: string) =>
    request<{ message: string }>(`/teams/${encodeURIComponent(teamId)}/leave`, { method: 'POST' }),
  inviteToTeam: (teamId: string, username: string) =>
    request<{ id: string; status: string }>(`/teams/${encodeURIComponent(teamId)}/invite`, {
      method: 'POST',
      body: JSON.stringify({ username }),
    }),
  respondInvite: (inviteId: string, accept: boolean) =>
    request<{ id: string; status: string }>(`/teams/invites/${encodeURIComponent(inviteId)}/respond`, {
      method: 'POST',
      body: JSON.stringify({ accept }),
    }),

  treasures: () => request<TreasureInventoryResponse>('/treasures'),
  discoverTreasure: (
    treasureId: string,
    payload: { lat?: number; lng?: number; qr_code?: string; is_dev_simulated?: boolean }
  ) =>
    request<{
      message: string;
      xp_awarded: number;
      unlocked_achievements: Array<{ slug: string; title: string; xp_bonus: number }>;
    }>(`/treasures/${encodeURIComponent(treasureId)}/discover`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  leaderboard: (scope: string, city?: string) => {
    const qs = new URLSearchParams({ scope });
    if (city) qs.set('city', city);
    return request<LeaderboardResponse>(`/leaderboards?${qs.toString()}`);
  },

  events: () => request<EventItem[]>('/events'),
  toggleEventJoin: (eventId: string) =>
    request<{ event_id: string; joined: boolean; participant_count: number }>(
      `/events/${encodeURIComponent(eventId)}/toggle-join`,
      { method: 'POST' }
    ),

  notifications: () => request<NotificationsResponse>('/social/notifications'),
  markAllNotificationsRead: () => request<{ updated: number }>('/social/notifications/read-all', { method: 'POST' }),
  blocks: () => request<BlockedUser[]>('/social/blocks'),
  blockUser: (username: string) =>
    request<{ message: string; blocked_user_id: string }>('/social/blocks', {
      method: 'POST',
      body: JSON.stringify({ username }),
    }),
  unblockUser: (userId: string) =>
    request<{ message: string }>(`/social/blocks/${encodeURIComponent(userId)}`, { method: 'DELETE' }),
  submitReport: (payload: { target_type: string; target_id: string; reason: string; details?: string }) =>
    request<{ id: string; status: string; message: string }>('/social/reports', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  businessPackages: () => request<CommercialPackage[]>('/business/packages'),
  myApplications: () => request<AdvertiserApplication[]>('/business/applications/mine'),
  submitApplication: (payload: {
    company_name: string;
    brand_name: string;
    business_category: string;
    contact_email: string;
    city_name: string;
    website_url?: string;
    is_agency_applicant: boolean;
    package_slug?: string;
    notes?: string;
  }) => request<AdvertiserApplication>('/business/applications', { method: 'POST', body: JSON.stringify(payload) }),
  myAgency: () => request<AgencyWorkspace>('/business/agency'),
  addAgencyClient: (payload: { brand_name: string; company_name: string; contact_email: string; city_name: string }) =>
    request('/business/agency/clients', { method: 'POST', body: JSON.stringify(payload) }),
  businessCampaigns: () => request<CampaignItem[]>('/business/campaigns'),
  createCampaign: (payload: {
    name: string;
    brand_name: string;
    campaign_type: string;
    objective: string;
    target_city: string;
    target_zone: string;
    budget_inr: number;
    reward_xp: number;
    agency_client_id?: string;
    terms_accepted: boolean;
    submit_for_review?: boolean;
  }) => request<CampaignItem>('/business/campaigns', { method: 'POST', body: JSON.stringify(payload) }),
  submitCampaign: (campaignId: string) =>
    request<CampaignItem>(`/business/campaigns/${encodeURIComponent(campaignId)}/submit`, { method: 'POST' }),
  payCampaignSandbox: (campaignId: string) =>
    request<{ message: string; campaign: CampaignItem }>(`/business/campaigns/${encodeURIComponent(campaignId)}/pay-sandbox`, {
      method: 'POST',
    }),
  trackCampaignEvent: (campaignId: string, event_type: string, zone_name: string) =>
    request(`/business/campaigns/${encodeURIComponent(campaignId)}/track`, {
      method: 'POST',
      body: JSON.stringify({ event_type, zone_name }),
    }),
  businessInvoices: () => request<InvoiceItem[]>('/business/invoices'),

  controlOverview: () => request<ControlOverview>('/control/overview'),
  controlEvidence: () => request<EvidenceQueueItem[]>('/control/evidence'),
  reviewEvidence: (evidenceId: string, decision: 'approved' | 'rejected', notes = '') =>
    request<{ id: string; review_status: string; mission_outcome?: { completed: boolean; xp_awarded: number } | null }>(
      `/control/evidence/${encodeURIComponent(evidenceId)}/review?decision=${encodeURIComponent(decision)}&notes=${encodeURIComponent(notes)}`,
      { method: 'PATCH' }
    ),
  controlReports: () => request<ReportQueueItem[]>('/control/reports'),
  reviewReport: (reportId: string, decision: 'actioned' | 'dismissed') =>
    request<{ id: string; status: string }>(
      `/control/reports/${encodeURIComponent(reportId)}/review?decision=${encodeURIComponent(decision)}`,
      { method: 'PATCH' }
    ),
  controlCampaigns: () => request<ControlCampaignItem[]>('/control/campaigns'),
  reviewCampaign: (campaignId: string, decision: string, notes = '') =>
    request<{ id: string; status: string }>(
      `/control/campaigns/${encodeURIComponent(campaignId)}/review?decision=${encodeURIComponent(decision)}&notes=${encodeURIComponent(notes)}`,
      { method: 'PATCH' }
    ),
  updateAdvertiserStatus: (applicationId: string, newStatus: string) =>
    request<{ id: string; status: string }>(
      `/control/advertisers/${encodeURIComponent(applicationId)}/status?new_status=${encodeURIComponent(newStatus)}`,
      { method: 'PATCH' }
    ),

  // Phase 5: AI Mission Engine, Mission/Location/City Governance & Analytics
  aiDrafts: () => request<{ total_generations: number; total_estimated_cost_usd: number; drafts: any[] }>('/control/ai/drafts'),
  generateAiDraft: (payload: {
    city_name: string;
    zone_name: string;
    category: string;
    difficulty: string;
    age_suitability: string;
    duration_minutes: number;
    reward_xp: number;
    participant_count: number;
    theme: string;
  }) => request<any>('/control/ai/generate', { method: 'POST', body: JSON.stringify(payload) }),
  approveAiDraft: (draftId: string) =>
    request<{ draft_id: string; safety_status: string; mission_id: string; mission_title: string }>(
      `/control/ai/drafts/${encodeURIComponent(draftId)}/approve`,
      { method: 'POST' }
    ),
  rejectAiDraft: (draftId: string) =>
    request<{ draft_id: string; safety_status: string }>(
      `/control/ai/drafts/${encodeURIComponent(draftId)}/reject`,
      { method: 'POST' }
    ),
  controlMissions: () => request<any[]>('/control/missions'),
  updateMissionStatus: (missionId: string, newStatus: string) =>
    request<{ id: string; status: string }>(
      `/control/missions/${encodeURIComponent(missionId)}/status?new_status=${encodeURIComponent(newStatus)}`,
      { method: 'PATCH' }
    ),
  duplicateMission: (missionId: string) =>
    request<{ id: string; title: string; status: string; stages_copied: number }>(
      `/control/missions/${encodeURIComponent(missionId)}/duplicate`,
      { method: 'POST' }
    ),
  controlLocations: () => request<any[]>('/control/locations'),
  updateLocationStatus: (locationId: string, newStatus: string) =>
    request<{ id: string; safety_status: string }>(
      `/control/locations/${encodeURIComponent(locationId)}/status?new_status=${encodeURIComponent(newStatus)}`,
      { method: 'PATCH' }
    ),
  createCity: (payload: {
    slug: string;
    name: string;
    state_name?: string;
    country_code: string;
    center_lat: number;
    center_lng: number;
    is_pilot_active: boolean;
  }) => request<any>('/control/cities', { method: 'POST', body: JSON.stringify(payload) }),
  controlAnalytics: () => request<any>('/control/analytics'),
};
