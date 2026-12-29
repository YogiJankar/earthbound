import React, { useState } from 'react';
import { Shield, Trash2 } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { useToast } from '../contexts/ToastContext';
import { api } from '../services/api';
import { AVATAR_OPTIONS, Badge, Button, Modal } from '../components/ui/Primitives';

export function ProfilePage() {
  const { user, refreshUser, logout } = useAuth();
  const toast = useToast();

  const [username, setUsername] = useState(user?.profile.username || '');
  const [cityName, setCityName] = useState(user?.profile.city_name || 'Mumbai');
  const [avatarKey, setAvatarKey] = useState(user?.profile.avatar_key || 'compass');
  const [language, setLanguage] = useState(user?.profile.preferred_language || 'en');
  const [visibility, setVisibility] = useState<'public' | 'team_only' | 'private'>(
    user?.profile.profile_visibility || 'public'
  );
  const [locOptIn, setLocOptIn] = useState(user?.profile.location_sharing_opt_in || false);
  const [saving, setSaving] = useState(false);

  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState('');
  const [deleting, setDeleting] = useState(false);

  if (!user) return null;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.updateProfile({
        username,
        city_name: cityName,
        avatar_key: avatarKey,
        preferred_language: language,
        profile_visibility: visibility,
        location_sharing_opt_in: locOptIn,
      });
      await refreshUser();
      toast.push('Profile and privacy settings saved.', 'success');
    } catch (err: any) {
      toast.push(err?.message || 'Failed to update profile.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteAccount = async (e: React.FormEvent) => {
    e.preventDefault();
    setDeleting(true);
    try {
      const res = await api.deleteAccount(deleteConfirm);
      toast.push(res.message, 'info');
      setDeleteOpen(false);
      await logout();
    } catch (err: any) {
      toast.push(err?.message || 'Account deletion failed.', 'error');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto flex flex-col gap-6 eb-fade-up">
      <div>
        <div className="flex items-center gap-2 mb-1">
          <Badge tone="cyan">Role: {user.role}</Badge>
          <Badge tone={user.email_verified ? 'emerald' : 'gold'}>
            {user.email_verified ? 'Email Verified' : 'Verification Pending'}
          </Badge>
        </div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold text-white tracking-tight">
          Explorer Profile & Privacy
        </h1>
        <p className="text-sm text-slate-300 mt-0.5">{user.email}</p>
      </div>

      <form onSubmit={handleSave} className="eb-panel rounded-2xl p-6 flex flex-col gap-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="flex flex-col gap-1.5">
            <label htmlFor="prof-username" className="text-xs font-medium text-slate-200">Username</label>
            <input
              id="prof-username"
              type="text"
              required
              minLength={3}
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="min-h-[44px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-white text-sm"
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <label htmlFor="prof-city" className="text-xs font-medium text-slate-200">City</label>
            <input
              id="prof-city"
              type="text"
              value={cityName}
              onChange={(e) => setCityName(e.target.value)}
              className="min-h-[44px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-white text-sm"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="flex flex-col gap-1.5">
            <label htmlFor="prof-visibility" className="text-xs font-medium text-slate-200">Profile visibility</label>
            <select
              id="prof-visibility"
              value={visibility}
              onChange={(e) => setVisibility(e.target.value as any)}
              className="min-h-[44px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-white text-sm"
            >
              <option value="public">Public (username & XP only)</option>
              <option value="team_only">Team members only</option>
              <option value="private">Private</option>
            </select>
          </div>
          <div className="flex flex-col gap-1.5">
            <label htmlFor="prof-lang" className="text-xs font-medium text-slate-200">Preferred language</label>
            <select
              id="prof-lang"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="min-h-[44px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-white text-sm"
            >
              <option value="en">English</option>
              <option value="hi">Hindi</option>
              <option value="mr">Marathi</option>
            </select>
          </div>
        </div>

        <fieldset>
          <legend className="text-xs font-medium text-slate-200 mb-2">Avatar</legend>
          <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
            {AVATAR_OPTIONS.map((av) => (
              <button
                key={av.key}
                type="button"
                onClick={() => setAvatarKey(av.key)}
                aria-pressed={avatarKey === av.key}
                className={`rounded-xl py-2 px-1 border text-center ${
                  avatarKey === av.key
                    ? 'bg-cyan-400/20 border-cyan-300 text-white'
                    : 'bg-[#050b18] border-sky-300/20 text-slate-300'
                }`}
              >
                <div className="text-xl">{av.emoji}</div>
                <div className="text-[10px] mt-0.5">{av.label}</div>
              </button>
            ))}
          </div>
        </fieldset>

        <div className="rounded-xl bg-[#050b18] border border-sky-300/20 p-4 flex items-start gap-3">
          <input
            id="prof-loc-optin"
            type="checkbox"
            checked={locOptIn}
            onChange={(e) => setLocOptIn(e.target.checked)}
            className="mt-1 w-4 h-4"
          />
          <label htmlFor="prof-loc-optin" className="text-xs text-slate-300 leading-relaxed">
            <strong className="text-white block mb-0.5">Approximate location storage (opt-in)</strong>
            When disabled, EARTHBOUND clears any stored approximate coordinates immediately. Exact live GPS is never
            shared with other players or sold to advertisers.
          </label>
        </div>

        <div className="flex justify-end">
          <Button type="submit" disabled={saving}>
            {saving ? 'Saving...' : 'Save changes'}
          </Button>
        </div>
      </form>

      {/* Notification & Accessibility Preferences */}
      <NotificationPreferencesCard />

      {/* Danger Zone: Account Deletion */}
      <section className="eb-panel rounded-2xl p-6 border-rose-400/30">
        <div className="flex items-start gap-3">
          <Shield className="w-5 h-5 text-rose-300 shrink-0 mt-0.5" />
          <div className="flex-1">
            <h2 className="font-display text-lg font-bold text-white">Delete Account & Data</h2>
            <p className="text-xs text-slate-300 mt-1">
              Permanently remove your profile, preferences, tokens, and mission attempts from EARTHBOUND.
            </p>
            <Button type="button" variant="danger" size="sm" className="mt-3" onClick={() => setDeleteOpen(true)}>
              <Trash2 className="w-3.5 h-3.5" /> Delete my account
            </Button>
          </div>
        </div>
      </section>

      <Modal
        open={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        titleId="delete-account-title"
        title="Confirm Account Deletion"
      >
        <form onSubmit={handleDeleteAccount} className="flex flex-col gap-4">
          <p className="text-sm text-slate-200">
            This action is irreversible. Type <code className="font-mono text-rose-300 font-bold">DELETE</code> below
            to permanently remove your account.
          </p>
          <input
            type="text"
            required
            aria-label="Type DELETE to confirm"
            value={deleteConfirm}
            onChange={(e) => setDeleteConfirm(e.target.value)}
            placeholder="DELETE"
            className="min-h-[44px] rounded-xl bg-[#050b18] border border-rose-400/40 px-3 text-white font-mono"
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" autoFocus onClick={() => setDeleteOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="danger" disabled={deleting || deleteConfirm.trim().toUpperCase() !== 'DELETE'}>
              {deleting ? 'Deleting...' : 'Permanently Delete'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

function NotificationPreferencesCard() {
  const { user, refreshUser } = useAuth();
  const toast = useToast();
  const [missionReminders, setMissionReminders] = useState(user?.preferences.notify_mission_reminders ?? true);
  const [treasureDrops, setTreasureDrops] = useState(user?.preferences.notify_treasure_drops ?? true);
  const [teamInvites, setTeamInvites] = useState(user?.preferences.notify_team_invites ?? true);
  const [events, setEvents] = useState(user?.preferences.notify_events ?? true);
  const [weeklySummary, setWeeklySummary] = useState(user?.preferences.notify_weekly_summary ?? false);
  const [reducedMotion, setReducedMotion] = useState(user?.preferences.reduced_motion_pref ?? false);
  const [saving, setSaving] = useState(false);

  const handleSavePrefs = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.updatePreferences({
        notify_mission_reminders: missionReminders,
        notify_treasure_drops: treasureDrops,
        notify_team_invites: teamInvites,
        notify_events: events,
        notify_weekly_summary: weeklySummary,
        reduced_motion_pref: reducedMotion,
      });
      await refreshUser();
      toast.push('Notification & accessibility preferences saved.', 'success');
    } catch (err: any) {
      toast.push(err?.message || 'Failed to save preferences.', 'error');
    } finally {
      setSaving(false);
    }
  };

  const items = [
    { id: 'pref-missions', label: 'Mission reminders', checked: missionReminders, set: setMissionReminders },
    { id: 'pref-treasures', label: 'Treasure drops', checked: treasureDrops, set: setTreasureDrops },
    { id: 'pref-teams', label: 'Team invitations', checked: teamInvites, set: setTeamInvites },
    { id: 'pref-events', label: 'Event announcements', checked: events, set: setEvents },
    { id: 'pref-weekly', label: 'Weekly explorer summary', checked: weeklySummary, set: setWeeklySummary },
    { id: 'pref-motion', label: 'Prefer reduced motion', checked: reducedMotion, set: setReducedMotion },
  ];

  return (
    <form onSubmit={handleSavePrefs} className="eb-panel rounded-2xl p-6 flex flex-col gap-4">
      <div>
        <h2 className="font-display text-lg font-bold text-white">Notification & Accessibility Preferences</h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Control which in-app notifications EARTHBOUND delivers. Opting out suppresses notifications immediately.
        </p>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {items.map((item) => (
          <label
            key={item.id}
            htmlFor={item.id}
            className="rounded-xl bg-[#050b18] border border-sky-300/20 px-3.5 py-3 flex items-center gap-3 text-xs text-slate-200 cursor-pointer"
          >
            <input
              id={item.id}
              type="checkbox"
              checked={item.checked}
              onChange={(e) => item.set(e.target.checked)}
              className="w-4 h-4"
            />
            <span>{item.label}</span>
          </label>
        ))}
      </div>
      <div className="flex justify-end">
        <Button type="submit" variant="secondary" size="sm" disabled={saving}>
          {saving ? 'Saving...' : 'Save Preferences'}
        </Button>
      </div>
    </form>
  );
}
