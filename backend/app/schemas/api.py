"""Pydantic v2 request and response schemas for EARTHBOUND Phase 1 API."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------- Auth ----------
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")
    avatar_key: str = Field(default="compass", max_length=40)
    preferred_language: str = Field(default="en", max_length=16)
    city_name: str = Field(default="Mumbai", max_length=100)
    interests: List[str] = Field(default_factory=list, max_length=10)
    privacy_consent: bool


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10)
    new_password: str = Field(min_length=8, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=10)


class DeleteAccountRequest(BaseModel):
    confirm_text: str
    password: Optional[str] = None


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    username: str
    display_name: Optional[str] = None
    avatar_key: str
    preferred_language: str
    city_name: str
    interests: List[str]
    profile_visibility: str
    location_sharing_opt_in: bool
    approx_lat: Optional[float] = None
    approx_lng: Optional[float] = None


class PreferencesOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    notify_mission_reminders: bool
    notify_treasure_drops: bool
    notify_team_invites: bool
    notify_events: bool
    notify_weekly_summary: bool
    reduced_motion_pref: bool


class StatsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    level: int
    total_xp: int
    missions_completed: int
    discoveries_count: int
    cities_explored: int
    current_streak_days: int
    longest_streak_days: int


class UserOut(BaseModel):
    id: str
    email: str
    role: str
    email_verified: bool
    privacy_consent_at: Optional[datetime] = None
    created_at: datetime
    profile: ProfileOut
    preferences: PreferencesOut
    stats: StatsOut


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    dev_verification_token: Optional[str] = None


# ---------- Player Profile Updates ----------
class UpdateProfileRequest(BaseModel):
    username: Optional[str] = Field(default=None, min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")
    display_name: Optional[str] = Field(default=None, max_length=100)
    avatar_key: Optional[str] = Field(default=None, max_length=40)
    preferred_language: Optional[str] = Field(default=None, max_length=16)
    city_name: Optional[str] = Field(default=None, max_length=100)
    interests: Optional[List[str]] = Field(default=None, max_length=10)
    profile_visibility: Optional[str] = Field(default=None, pattern=r"^(public|team_only|private)$")
    location_sharing_opt_in: Optional[bool] = None
    approx_lat: Optional[float] = Field(default=None, ge=-90, le=90)
    approx_lng: Optional[float] = Field(default=None, ge=-180, le=180)


class UpdatePreferencesRequest(BaseModel):
    notify_mission_reminders: Optional[bool] = None
    notify_treasure_drops: Optional[bool] = None
    notify_team_invites: Optional[bool] = None
    notify_events: Optional[bool] = None
    notify_weekly_summary: Optional[bool] = None
    reduced_motion_pref: Optional[bool] = None


# ---------- World & Missions ----------
class LocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    zone_name: str
    name: str
    description: Optional[str] = None
    category: str
    lat: float
    lng: float
    proximity_radius_m: int
    safety_status: str
    accessibility_notes: Optional[str] = None
    is_exclusion_zone: bool
    data_origin: str


class CityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    state_name: Optional[str] = None
    country_code: str
    center_lat: float
    center_lng: float
    default_zoom: float
    is_pilot_active: bool


class MissionOut(BaseModel):
    id: str
    title: str
    description: str
    category: str
    difficulty: str
    estimated_minutes: int
    reward_xp: int
    verification_method: str
    safety_guidance: str
    instructions: str
    completion_conditions: str
    status: str
    is_sponsored: bool
    sponsor_name: Optional[str] = None
    is_daily: bool
    expires_at: Optional[datetime] = None
    data_origin: str
    location: Optional[LocationOut] = None
    distance_km: Optional[float] = None
    attempt_status: Optional[str] = None


class TreasureOut(BaseModel):
    id: str
    title: str
    clue_text: str
    rarity: str
    xp_reward: int
    status: str
    data_origin: str
    location: Optional[LocationOut] = None


# ---------- Business ----------
class AdvertiserApplicationCreate(BaseModel):
    company_name: str = Field(min_length=2, max_length=160)
    brand_name: str = Field(min_length=2, max_length=160)
    business_category: str = Field(min_length=2, max_length=80)
    contact_email: EmailStr
    city_name: str = Field(default="Mumbai", max_length=100)
    website_url: Optional[str] = Field(default=None, max_length=255)
    is_agency_applicant: bool = False
    package_slug: Optional[str] = Field(default="discovery-starter", max_length=64)
    notes: Optional[str] = Field(default=None, max_length=1000)


class AdvertiserApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    company_name: str
    brand_name: str
    business_category: str
    contact_email: str
    city_name: str
    website_url: Optional[str] = None
    is_agency_applicant: bool
    package_slug: Optional[str] = None
    status: str
    notes: Optional[str] = None
    created_at: datetime


class CommercialPackageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    starting_price_inr: Optional[int] = None
    is_custom_quote: bool
    is_illustrative_price: bool
    summary: str
    benefits: List[str]
