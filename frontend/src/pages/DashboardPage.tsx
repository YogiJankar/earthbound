import React, { useCallback, useEffect, useState } from 'react';
import {
  Award,
  Compass,
  Flame,
  Gem,
  MailCheck,
  MapPin,
  Shield,
  Sparkles,
  Trophy,
  Users,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { useToast } from '../contexts/ToastContext';
import { api } from '../services/api';
import type { AppRoute, DashboardData, XpLedgerResponse } from '../types';
import { Badge, Button, ErrorBanner, getAvatarEmoji } from '../components/ui/Primitives';

export function DashboardPage({ onNavigate }: { onNavigate: (r: AppRoute) => void }) {
  const { user, devVerificationToken, refreshUser, clearDevVerificationToken } = useAuth();
  const toast = useToast();
  const [data, setData] = useState<DashboardData | null>(null);
  const [ledger, setLedger] = useState<XpLedgerResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [res, xpRes] = await Promise.all([api.dashboard(), api.xpLedger()]);
      setData(res);
      setLedger(xpRes);
    } catch (err: any) {
      setError(err?.message || 'Unable to load dashboard.');
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleVerifyDevEmail = async () => {
    if (!devVerificationToken) return;
    setVerifying(true);
    try {
      const res = await api.verifyEmail(devVerificationToken);
      toast.push(res.message, 'success');
      clearDevVerificationToken();
      await refreshUser();
      await load();
    } catch (err: any) {
      toast.push(err?.message || 'Verification failed.', 'error');
    } finally {
      setVerifying(false);
    }
  };

  if (error) {
    return <ErrorBanner message={error} onRetry={load} />;
  }

  if (!data || !user) {
    return (
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 animate-pulse">
        {[1, 2, 3].map((i) => (
          <div key={i} className="h-32 rounded-2xl bg-[#0b162c]/70 border border-sky-300/15" />
        ))}
      </div>
    );
  }

  const p = data.player;
  const xpPct = Math.min(100, Math.round((p.xp_in_level / p.xp_for_next_level) * 100));

  return (
    <div className="flex flex-col gap-6 eb-fade-up">
      {/* Dev Email Verification Banner */}
      {!p.email_verified && (
        <div className="rounded-2xl border border-amber-300/40 bg-amber-950/30 p-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-start gap-3">
            <MailCheck className="w-5 h-5 text-amber-300 shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-semibold text-amber-100">Verify your email to unlock First Signal (+50 XP)</p>
              <p className="text-xs text-amber-200/80 mt-0.5">
                {devVerificationToken
                  ? 'SMTP is not configured in dev mode. Use the button to verify via the real backend token.'
                  : 'Check your email inbox to confirm your account.'}
              </p>
            </div>
          </div>
          {devVerificationToken && (
            <Button type="button" variant="gold" size="sm" onClick={handleVerifyDevEmail} disabled={verifying}>
              {verifying ? 'Verifying...' : 'Verify Email (Dev Token)'}
            </Button>
          )}
        </div>
      )}

      {/* Hero Status Header */}
      <section className="eb-panel rounded-2xl p-6 relative overflow-hidden">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 rounded-2xl bg-cyan-400/15 border border-cyan-300/40 flex items-center justify-center text-3xl shrink-0">
              {getAvatarEmoji(p.avatar_key)}
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h1 className="font-display text-2xl sm:text-3xl font-bold text-white tracking-tight">
                  {p.username}
                </h1>
                <Badge tone="gold">Level {p.level}</Badge>
                <Badge tone="slate">{p.city_name}</Badge>
              </div>
              <div className="mt-2.5 flex items-center gap-3">
                <div className="w-48 sm:w-64 h-2.5 rounded-full bg-[#050b18] border border-sky-300/20 overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-[#00e5ff] to-[#7dd3fc] transition-all duration-500"
                    style={{ width: `${xpPct}%` }}
                  />
                </div>
                <span className="text-xs font-mono text-cyan-200">
                  {p.total_xp} XP · {p.xp_in_level}/{p.xp_for_next_level} to LVL {p.level + 1}
                </span>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap gap-3">
            <Button type="button" onClick={() => onNavigate('explorer')}>
              <Compass className="w-4 h-4" />
              Open Earth Explorer
            </Button>
          </div>
        </div>

        {/* Real DB-backed KPI strip */}
        <div className="mt-6 grid grid-cols-2 sm:grid-cols-4 gap-3">
          <StatTile
            icon={<Trophy className="w-4 h-4 text-amber-300" />}
            label="Rank (Live DB)"
            value={p.total_registered_players > 0 ? `#${p.leaderboard_rank}` : 'Unranked'}
            sub={p.total_registered_players > 0 ? `of ${p.total_registered_players} players` : '0 player accounts yet'}
          />
          <StatTile icon={<MapPin className="w-4 h-4 text-cyan-300" />} label="Missions Accepted" value={String(p.missions_accepted)} sub={`${p.missions_completed} completed`} />
          <StatTile icon={<Sparkles className="w-4 h-4 text-emerald-300" />} label="Discoveries" value={String(p.discoveries_count)} sub="Phase 2 verification" />
          <StatTile icon={<Flame className="w-4 h-4 text-amber-300" />} label="Daily Streak" value={`${p.current_streak_days}d`} sub={`${p.cities_explored} cities`} />
        </div>
      </section>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left 2 Columns: Daily Mission + Nearby */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          {data.daily_mission && (
            <section className="eb-panel rounded-2xl p-5 border-cyan-300/35">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <div className="flex items-center gap-2">
                  <Badge tone="cyan">Daily Mission</Badge>
                  <Badge tone="slate">Pilot Seed</Badge>
                </div>
                <span className="font-mono text-sm font-semibold text-amber-300">
                  +{data.daily_mission.reward_xp} XP
                </span>
              </div>
              <h2 className="font-display text-xl font-bold text-white">{data.daily_mission.title}</h2>
              <p className="mt-1.5 text-sm text-slate-300 leading-relaxed">{data.daily_mission.description}</p>
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                <span className="text-xs text-slate-300">
                  {data.daily_mission.zone_name} · {data.daily_mission.difficulty} · ~{data.daily_mission.estimated_minutes} min
                </span>
                <Button type="button" size="sm" onClick={() => onNavigate('explorer')}>
                  {data.daily_mission.attempt_status === 'accepted' ? 'View Accepted Briefing' : 'Inspect on Map'}
                </Button>
              </div>
            </section>
          )}

          {/* Nearby Missions */}
          <section>
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-display text-lg font-bold text-white">Mumbai Pilot Missions</h2>
              <button
                type="button"
                onClick={() => onNavigate('explorer')}
                className="text-xs text-cyan-300 hover:underline"
              >
                Explore all on map →
              </button>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {data.nearby_missions.map((m) => (
                <article key={m.id} className="eb-panel eb-panel-hover rounded-2xl p-4 flex flex-col justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                      <Badge tone={m.is_sponsored ? 'gold' : 'cyan'}>
                        {m.is_sponsored ? 'SPONSORED' : m.category}
                      </Badge>
                      <span className="font-mono text-xs font-semibold text-amber-300">+{m.reward_xp} XP</span>
                    </div>
                    <h3 className="font-display font-semibold text-base text-white">{m.title}</h3>
                    <p className="mt-1 text-xs text-slate-300 line-clamp-2">{m.description}</p>
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-slate-400 pt-2 border-t border-white/10">
                    <span>{m.zone_name} · {m.difficulty}</span>
                    <span className="text-cyan-200 font-medium">
                      {m.attempt_status ? m.attempt_status.toUpperCase() : 'Candidate'}
                    </span>
                  </div>
                </article>
              ))}
            </div>
          </section>

          {/* Clearly Labelled Sponsored Opportunity */}
          {data.sponsored_opportunity && (
            <section className="eb-panel rounded-2xl p-5 border-amber-300/35">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                <Badge tone="gold">SPONSORED EXAMPLE</Badge>
                <span className="text-[11px] font-mono text-amber-200/80">Optional · Free to play</span>
              </div>
              <h2 className="font-display text-lg font-bold text-white">{data.sponsored_opportunity.title}</h2>
              <p className="mt-1 text-sm text-slate-300">{data.sponsored_opportunity.description}</p>
              <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-300">
                <span>Partner: {data.sponsored_opportunity.sponsor_name}</span>
                <button
                  type="button"
                  onClick={() => onNavigate('business')}
                  className="text-amber-300 hover:underline font-medium"
                >
                  Sponsor a mission →
                </button>
              </div>
            </section>
          )}
        </div>

        {/* Right Column: Treasures, Achievements, Phase Notices */}
        <div className="flex flex-col gap-6">
          <section className="eb-panel rounded-2xl p-5">
            <div className="flex items-center gap-2 mb-3">
              <Gem className="w-4 h-4 text-cyan-300" />
              <h2 className="font-display text-base font-bold text-white">Treasure Drops (Preview)</h2>
            </div>
            <div className="flex flex-col gap-3">
              {data.treasures.map((t) => {
                const tone =
                  t.rarity === 'legendary'
                    ? 'gold'
                    : t.rarity === 'epic'
                      ? 'violet'
                      : t.rarity === 'rare'
                        ? 'cyan'
                        : 'slate';
                return (
                  <div key={t.id} className="rounded-xl bg-[#050b18]/80 border border-sky-300/15 p-3">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-medium text-white">{t.title}</span>
                      <Badge tone={tone}>{t.rarity}</Badge>
                    </div>
                    <p className="text-xs text-slate-400 mt-1">{t.zone_name} · +{t.xp_reward} XP</p>
                  </div>
                );
              })}
            </div>
          </section>

          <section className="eb-panel rounded-2xl p-5">
            <div className="flex items-center gap-2 mb-3">
              <Award className="w-4 h-4 text-amber-300" />
              <h2 className="font-display text-base font-bold text-white">Achievements</h2>
            </div>
            <div className="flex flex-col gap-2.5">
              {data.achievements.map((a) => (
                <div
                  key={a.id}
                  className={`rounded-xl border px-3 py-2.5 flex items-center justify-between gap-3 ${
                    a.unlocked
                      ? 'border-emerald-400/40 bg-emerald-950/25'
                      : 'border-sky-300/15 bg-[#050b18]/60 opacity-80'
                  }`}
                >
                  <div>
                    <p className="text-xs font-semibold text-white">{a.title}</p>
                    <p className="text-[11px] text-slate-400">{a.description}</p>
                  </div>
                  <Badge tone={a.unlocked ? 'emerald' : 'slate'}>
                    {a.unlocked ? 'Unlocked' : `+${a.xp_bonus} XP`}
                  </Badge>
                </div>
              ))}
            </div>
          </section>

          <section className="eb-panel rounded-2xl p-5">
            <div className="flex items-center justify-between gap-2 mb-3">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-emerald-300" />
                <h2 className="font-display text-base font-bold text-white">XP Activity Ledger</h2>
              </div>
              <span className="font-mono text-xs text-cyan-200">{ledger?.total_xp ?? p.total_xp} XP</span>
            </div>
            {!ledger || ledger.transactions.length === 0 ? (
              <p className="text-xs text-slate-400">
                Complete your first mission stage or verify email to record XP transactions here.
              </p>
            ) : (
              <div className="flex flex-col gap-2 max-h-56 overflow-y-auto pr-1">
                {ledger.transactions.map((tx) => (
                  <div
                    key={tx.id}
                    className="rounded-xl bg-[#050b18]/80 border border-sky-300/15 px-3 py-2 flex items-center justify-between gap-2 text-xs"
                  >
                    <div className="min-w-0">
                      <p className="text-slate-100 truncate">{tx.reason}</p>
                      <p className="text-[10px] font-mono text-slate-400">
                        {new Date(tx.created_at).toLocaleString()}
                      </p>
                    </div>
                    <span className="font-mono font-semibold text-amber-300 whitespace-nowrap shrink-0">
                      +{tx.amount} XP
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="eb-panel rounded-2xl p-5">
            <div className="flex items-center gap-2 mb-2.5">
              <Users className="w-4 h-4 text-sky-300" />
              <h2 className="font-display text-base font-bold text-white">Upcoming Phases</h2>
            </div>
            <ul className="text-xs text-slate-300 space-y-2 leading-relaxed">
              <li className="flex gap-2">
                <Shield className="w-3.5 h-3.5 text-emerald-300 shrink-0 mt-0.5" />
                <span>Phase 2 Game Engine is live: proximity check-in, clues, QR, photo moderation & XP ledger.</span>
              </li>
              <li className="flex gap-2">
                <Users className="w-3.5 h-3.5 text-emerald-300 shrink-0 mt-0.5" />
                <span>Phase 3 Multiplayer is live: open Arena for teams, treasure hunts, leaderboards, events & safety.</span>
              </li>
              <li className="flex gap-2">
                <Sparkles className="w-3.5 h-3.5 text-emerald-300 shrink-0 mt-0.5" />
                <span>Phase 4 Commercial Portal is live: campaigns, isolated agencies, sandbox invoices & CSV reports.</span>
              </li>
            </ul>
          </section>
        </div>
      </div>
    </div>
  );
}

function StatTile({
  icon,
  label,
  value,
  sub,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  sub: string;
}) {
  return (
    <div className="rounded-xl bg-[#050b18]/80 border border-sky-300/15 px-3.5 py-3">
      <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
        {icon}
        <span>{label}</span>
      </div>
      <div className="font-display text-xl font-bold text-white mt-1">{value}</div>
      <div className="text-[11px] text-slate-400">{sub}</div>
    </div>
  );
}
