import React, { useCallback, useEffect, useState } from 'react';
import {
  Ban,
  Calendar,
  Flag,
  Gem,
  Navigation,
  QrCode,
  ShieldAlert,
  Sparkles,
  Trophy,
  UserPlus,
  Users,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { useToast } from '../contexts/ToastContext';
import { api } from '../services/api';
import type {
  BlockedUser,
  EventItem,
  LeaderboardResponse,
  TeamInviteItem,
  TeamSummary,
  TreasureInventoryResponse,
  TreasureItem,
} from '../types';
import { Badge, Button, ErrorBanner, Modal, getAvatarEmoji } from '../components/ui/Primitives';

type Tab = 'teams' | 'treasures' | 'leaderboards' | 'events' | 'safety';

export function MultiplayerPage() {
  const { refreshUser } = useAuth();
  const toast = useToast();
  const [tab, setTab] = useState<Tab>('teams');
  const [error, setError] = useState<string | null>(null);

  // Teams
  const [teams, setTeams] = useState<TeamSummary[]>([]);
  const [invites, setInvites] = useState<TeamInviteItem[]>([]);
  const [newTeamName, setNewTeamName] = useState('');
  const [newTeamDesc, setNewTeamDesc] = useState('');
  const [joinCode, setJoinCode] = useState('');
  const [inviteUsernames, setInviteUsernames] = useState<Record<string, string>>({});

  // Treasures
  const [treasureData, setTreasureData] = useState<TreasureInventoryResponse | null>(null);
  const [selectedTreasure, setSelectedTreasure] = useState<TreasureItem | null>(null);
  const [treasureQr, setTreasureQr] = useState('');
  const [discovering, setDiscovering] = useState(false);

  // Leaderboards
  const [lbScope, setLbScope] = useState('global');
  const [lb, setLb] = useState<LeaderboardResponse | null>(null);

  // Events
  const [events, setEvents] = useState<EventItem[]>([]);

  // Safety (blocks & reports)
  const [blocks, setBlocks] = useState<BlockedUser[]>([]);
  const [blockName, setBlockName] = useState('');
  const [reportTargetType, setReportTargetType] = useState('player');
  const [reportTargetId, setReportTargetId] = useState('');
  const [reportReason, setReportReason] = useState('');

  const loadTeams = useCallback(async () => {
    const res = await api.teams();
    setTeams(res.teams);
    setInvites(res.pending_invites);
  }, []);

  const loadTreasures = useCallback(async () => {
    setTreasureData(await api.treasures());
  }, []);

  const loadLeaderboard = useCallback(async (scope: string) => {
    setLb(await api.leaderboard(scope));
  }, []);

  const loadEvents = useCallback(async () => {
    setEvents(await api.events());
  }, []);

  const loadBlocks = useCallback(async () => {
    setBlocks(await api.blocks());
  }, []);

  useEffect(() => {
    setError(null);
    const run = async () => {
      try {
        if (tab === 'teams') await loadTeams();
        else if (tab === 'treasures') await loadTreasures();
        else if (tab === 'leaderboards') await loadLeaderboard(lbScope);
        else if (tab === 'events') await loadEvents();
        else if (tab === 'safety') await loadBlocks();
      } catch (err: any) {
        setError(err?.message || 'Unable to load multiplayer data.');
      }
    };
    void run();
  }, [tab, lbScope, loadTeams, loadTreasures, loadLeaderboard, loadEvents, loadBlocks]);

  const handleCreateTeam = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createTeam({ name: newTeamName, description: newTeamDesc || undefined, city_name: 'Mumbai', is_public: true });
      setNewTeamName('');
      setNewTeamDesc('');
      toast.push('Team created!', 'success');
      await loadTeams();
    } catch (err: any) {
      toast.push(err?.message || 'Could not create team.', 'error');
    }
  };

  const handleJoinCode = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.joinTeamByCode(joinCode);
      setJoinCode('');
      toast.push('Joined team via invite code!', 'success');
      await loadTeams();
    } catch (err: any) {
      toast.push(err?.message || 'Invalid invite code.', 'error');
    }
  };

  const handleInvite = async (teamId: string) => {
    const u = (inviteUsernames[teamId] || '').trim();
    if (!u) return;
    try {
      await api.inviteToTeam(teamId, u);
      setInviteUsernames((prev) => ({ ...prev, [teamId]: '' }));
      toast.push(`Invited ${u}!`, 'success');
    } catch (err: any) {
      toast.push(err?.message || 'Invite failed.', 'error');
    }
  };

  const handleDiscoverTreasure = async (simulated: boolean) => {
    if (!selectedTreasure) return;
    setDiscovering(true);
    const submit = async (lat: number, lng: number, isSim: boolean) => {
      try {
        const res = await api.discoverTreasure(selectedTreasure.id, {
          lat,
          lng,
          qr_code: treasureQr || undefined,
          is_dev_simulated: isSim,
        });
        const achText = res.unlocked_achievements.length
          ? ` Unlocked: ${res.unlocked_achievements.map((a) => a.title).join(', ')}!`
          : '';
        toast.push(`${res.message}${achText}`, 'success');
        setSelectedTreasure(null);
        setTreasureQr('');
        await Promise.all([loadTreasures(), refreshUser()]);
      } catch (err: any) {
        toast.push(err?.message || 'Discovery failed.', 'error');
      } finally {
        setDiscovering(false);
      }
    };

    if (simulated && selectedTreasure.lat !== null && selectedTreasure.lng !== null) {
      await submit(selectedTreasure.lat, selectedTreasure.lng, true);
      return;
    }

    if (!navigator.geolocation) {
      toast.push('Geolocation not supported.', 'error');
      setDiscovering(false);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => void submit(pos.coords.latitude, pos.coords.longitude, false),
      () => {
        toast.push('Location permission denied.', 'error');
        setDiscovering(false);
      }
    );
  };

  const handleToggleEvent = async (ev: EventItem) => {
    try {
      const res = await api.toggleEventJoin(ev.id);
      toast.push(res.joined ? `RSVP confirmed for ${ev.title}!` : `Left ${ev.title}.`, 'success');
      await loadEvents();
    } catch (err: any) {
      toast.push(err?.message || 'Could not update RSVP.', 'error');
    }
  };

  const handleBlock = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.blockUser(blockName);
      setBlockName('');
      toast.push(res.message, 'info');
      await loadBlocks();
    } catch (err: any) {
      toast.push(err?.message || 'Block failed.', 'error');
    }
  };

  const handleReport = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.submitReport({
        target_type: reportTargetType,
        target_id: reportTargetId,
        reason: reportReason,
      });
      setReportTargetId('');
      setReportReason('');
      toast.push(res.message, 'success');
    } catch (err: any) {
      toast.push(err?.message || 'Report failed.', 'error');
    }
  };

  const tabs: Array<{ id: Tab; label: string; icon: React.ReactNode }> = [
    { id: 'teams', label: 'Teams', icon: <Users className="w-4 h-4" /> },
    { id: 'treasures', label: 'Treasures', icon: <Gem className="w-4 h-4" /> },
    { id: 'leaderboards', label: 'Leaderboards', icon: <Trophy className="w-4 h-4" /> },
    { id: 'events', label: 'Events', icon: <Calendar className="w-4 h-4" /> },
    { id: 'safety', label: 'Safety', icon: <ShieldAlert className="w-4 h-4" /> },
  ];

  return (
    <div className="flex flex-col gap-6 eb-fade-up">
      <div>
        <div className="flex flex-wrap items-center gap-2 mb-1">
          <Badge tone="cyan">Phase 3 Multiplayer</Badge>
          <Badge tone="slate">Live DB Social & Rankings</Badge>
        </div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold text-white tracking-tight">
          Explorer Arena
        </h1>
        <p className="text-sm text-slate-300 mt-0.5">
          Teams, digital treasure drops, live leaderboards, city events, and safety controls.
        </p>
      </div>

      {/* Sub-navigation Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-sky-300/20 pb-3" role="tablist" aria-label="Multiplayer sections">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            onClick={() => setTab(t.id)}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium transition-colors ${
              tab === t.id
                ? 'bg-cyan-400/20 text-cyan-200 border border-cyan-300/50'
                : 'text-slate-300 hover:text-white hover:bg-white/5 border border-transparent'
            }`}
          >
            {t.icon}
            {t.label}
          </button>
        ))}
      </div>

      {error && <ErrorBanner message={error} />}

      {/* ---------- TEAMS ---------- */}
      {tab === 'teams' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="flex flex-col gap-4">
            <form onSubmit={handleCreateTeam} className="eb-panel rounded-2xl p-5 flex flex-col gap-3">
              <h2 className="font-display text-base font-bold text-white">Create a Team</h2>
              <input
                required
                minLength={3}
                value={newTeamName}
                onChange={(e) => setNewTeamName(e.target.value)}
                placeholder="Team name (e.g., Marine Nighthawks)"
                className="min-h-[42px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white"
              />
              <input
                value={newTeamDesc}
                onChange={(e) => setNewTeamDesc(e.target.value)}
                placeholder="Short description (optional)"
                className="min-h-[42px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white"
              />
              <Button type="submit" size="sm">Create Team</Button>
            </form>

            <form onSubmit={handleJoinCode} className="eb-panel rounded-2xl p-5 flex flex-col gap-3">
              <h2 className="font-display text-base font-bold text-white">Join by Invite Code</h2>
              <div className="flex gap-2">
                <input
                  required
                  value={joinCode}
                  onChange={(e) => setJoinCode(e.target.value)}
                  placeholder="EB-XXXX"
                  className="flex-1 min-h-[42px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm font-mono text-white uppercase"
                />
                <Button type="submit" variant="secondary" size="sm">Join</Button>
              </div>
            </form>
          </div>

          <div className="lg:col-span-2 flex flex-col gap-4">
            {invites.length > 0 && (
              <div className="eb-panel rounded-2xl p-4 border-amber-300/40 space-y-2">
                <h2 className="font-display text-sm font-bold text-amber-200">Pending Team Invites</h2>
                {invites.map((inv) => (
                  <div key={inv.id} className="flex flex-wrap items-center justify-between gap-2 text-xs bg-[#050b18] rounded-xl p-3">
                    <span><strong>{inv.team_name}</strong> invited by {inv.inviter_username}</span>
                    <div className="flex gap-2">
                      <Button size="sm" onClick={async () => { await api.respondInvite(inv.id, true); await loadTeams(); toast.push('Joined team!', 'success'); }}>Accept</Button>
                      <Button size="sm" variant="secondary" onClick={async () => { await api.respondInvite(inv.id, false); await loadTeams(); }}>Decline</Button>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {teams.length === 0 ? (
              <div className="eb-panel rounded-2xl p-6 text-sm text-slate-300">
                No teams yet. Create the first Mumbai squad to compete on the Team Leaderboard!
              </div>
            ) : (
              teams.map((tm) => (
                <article key={tm.id} className="eb-panel rounded-2xl p-5 flex flex-col gap-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h3 className="font-display text-lg font-bold text-white">{tm.name}</h3>
                      <p className="text-xs text-slate-400">{tm.city_name} · {tm.member_count} members · {tm.missions_completed} completed</p>
                    </div>
                    <Badge tone="gold">{tm.total_xp} XP</Badge>
                  </div>
                  {tm.description && <p className="text-xs text-slate-300">{tm.description}</p>}

                  {tm.is_member ? (
                    <div className="pt-3 border-t border-white/10 space-y-3">
                      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                        <span className="font-mono text-cyan-200">Invite Code: <strong>{tm.invite_code}</strong></span>
                        <Button size="sm" variant="danger" onClick={async () => { await api.leaveTeam(tm.id); await loadTeams(); toast.push('Left team.', 'info'); }}>
                          Leave Team
                        </Button>
                      </div>
                      <div className="flex gap-2">
                        <input
                          value={inviteUsernames[tm.id] || ''}
                          onChange={(e) => setInviteUsernames((prev) => ({ ...prev, [tm.id]: e.target.value }))}
                          placeholder="Invite player by username..."
                          className="flex-1 min-h-[38px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-xs text-white"
                        />
                        <Button size="sm" variant="secondary" onClick={() => void handleInvite(tm.id)}>
                          <UserPlus className="w-3.5 h-3.5" /> Invite
                        </Button>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        {tm.members.map((m) => (
                          <span key={m.username} className="rounded-full bg-[#050b18] border border-sky-300/20 px-2.5 py-1 text-[11px] text-slate-200">
                            {getAvatarEmoji(m.avatar_key)} {m.username} · {m.total_xp} XP
                          </span>
                        ))}
                      </div>
                    </div>
                  ) : (
                    <div>
                      <Button size="sm" variant="secondary" onClick={async () => { await api.joinTeam(tm.id); await loadTeams(); toast.push(`Joined ${tm.name}!`, 'success'); }}>
                        Join Public Team
                      </Button>
                    </div>
                  )}
                </article>
              ))
            )}
          </div>
        </div>
      )}

      {/* ---------- TREASURES ---------- */}
      {tab === 'treasures' && treasureData && (
        <div className="flex flex-col gap-4">
          <div className="eb-panel rounded-2xl p-4 flex flex-wrap items-center justify-between gap-2 text-sm">
            <span className="text-slate-200">
              Collection Inventory: <strong className="text-cyan-300">{treasureData.discovered_count} / {treasureData.total_count}</strong> relics unlocked
            </span>
            <span className="text-xs text-amber-200">Digital collectibles only — never dig or disturb public property.</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {treasureData.treasures.map((t) => {
              const tone = t.rarity === 'legendary' ? 'gold' : t.rarity === 'epic' ? 'violet' : t.rarity === 'rare' ? 'cyan' : 'slate';
              return (
                <article key={t.id} className={`eb-panel rounded-2xl p-5 flex flex-col justify-between gap-3 ${t.discovered ? 'border-emerald-400/40' : ''}`}>
                  <div>
                    <div className="flex items-center justify-between gap-2 mb-2">
                      <Badge tone={tone}>{t.rarity}</Badge>
                      <span className="font-mono text-xs text-amber-300 font-semibold">+{t.xp_reward} XP</span>
                    </div>
                    <h3 className="font-display text-lg font-bold text-white">{t.title}</h3>
                    <p className="text-xs text-slate-300 mt-1">{t.clue_text}</p>
                    <p className="text-[11px] text-slate-400 mt-2">{t.zone_name} · Radius {t.proximity_radius_m}m</p>
                  </div>
                  <div className="flex items-center justify-between pt-2 border-t border-white/10">
                    {t.discovered ? (
                      <Badge tone="emerald">In Inventory</Badge>
                    ) : (
                      <Button size="sm" onClick={() => { setSelectedTreasure(t); setTreasureQr(''); }}>
                        <Gem className="w-3.5 h-3.5" /> Discover Relic
                      </Button>
                    )}
                    {t.requires_qr && !t.discovered && <span className="text-[11px] text-slate-400">QR required</span>}
                  </div>
                </article>
              );
            })}
          </div>
        </div>
      )}

      {/* ---------- LEADERBOARDS ---------- */}
      {tab === 'leaderboards' && (
        <div className="flex flex-col gap-4">
          <div className="flex flex-wrap gap-2">
            {['global', 'city', 'nearby', 'weekly', 'monthly', 'team'].map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setLbScope(s)}
                className={`px-3.5 py-1.5 rounded-full text-xs font-medium border capitalize ${
                  lbScope === s
                    ? 'bg-amber-400/20 border-amber-300/60 text-amber-200'
                    : 'bg-[#050b18] border-sky-300/20 text-slate-300 hover:text-white'
                }`}
              >
                {s}
              </button>
            ))}
          </div>

          {lb?.privacy_note && (
            <p className="text-xs text-slate-400">{lb.privacy_note}</p>
          )}

          <div className="eb-panel rounded-2xl p-5 overflow-x-auto">
            {!lb || lb.entries.length === 0 ? (
              <p className="text-sm text-slate-400">No entries for this scope yet.</p>
            ) : (
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-white/10 text-xs text-slate-400">
                    <th className="py-2 pr-4">Rank</th>
                    <th className="py-2 pr-4">{lb.scope === 'team' ? 'Team' : 'Explorer'}</th>
                    <th className="py-2 pr-4">City</th>
                    <th className="py-2 pr-4">Completed</th>
                    <th className="py-2 text-right">XP</th>
                  </tr>
                </thead>
                <tbody>
                  {lb.entries.map((row) => (
                    <tr key={`${row.rank}-${row.username || row.name}`} className={`border-b border-white/5 ${row.is_me ? 'bg-cyan-400/10' : ''}`}>
                      <td className="py-2.5 pr-4 font-mono text-amber-300 font-bold">#{row.rank}</td>
                      <td className="py-2.5 pr-4 text-white font-medium">
                        {lb.scope === 'team' ? row.name : `${getAvatarEmoji(row.avatar_key || 'compass')} ${row.username}`}
                        {row.is_me && <Badge tone="cyan" className="ml-2">You</Badge>}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-300 text-xs">{row.city_name}</td>
                      <td className="py-2.5 pr-4 text-slate-300 text-xs">{row.missions_completed}</td>
                      <td className="py-2.5 text-right font-mono font-semibold text-cyan-200">{row.score_xp} XP</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}

      {/* ---------- EVENTS ---------- */}
      {tab === 'events' && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {events.map((ev) => (
            <article key={ev.id} className="eb-panel rounded-2xl p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <Badge tone={ev.status === 'active' ? 'emerald' : 'cyan'}>{ev.status}</Badge>
                  <Badge tone="slate">{ev.event_type.replace(/_/g, ' ')}</Badge>
                </div>
                <h3 className="font-display text-lg font-bold text-white">{ev.title}</h3>
                <p className="text-xs text-slate-300 mt-1.5 leading-relaxed">{ev.description}</p>
                <p className="text-[11px] font-mono text-slate-400 mt-2">
                  {ev.city_name} · {ev.participant_count} RSVPs · {ev.data_origin}
                </p>
              </div>
              <Button
                type="button"
                variant={ev.joined ? 'secondary' : 'primary'}
                size="sm"
                onClick={() => void handleToggleEvent(ev)}
              >
                {ev.joined ? 'Leave RSVP' : 'RSVP / Join Event'}
              </Button>
            </article>
          ))}
        </div>
      )}

      {/* ---------- SAFETY: BLOCK & REPORT ---------- */}
      {tab === 'safety' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="eb-panel rounded-2xl p-5 flex flex-col gap-4">
            <div className="flex items-center gap-2">
              <Ban className="w-5 h-5 text-rose-300" />
              <h2 className="font-display text-lg font-bold text-white">Blocked Players</h2>
            </div>
            <form onSubmit={handleBlock} className="flex gap-2">
              <input
                required
                value={blockName}
                onChange={(e) => setBlockName(e.target.value)}
                placeholder="Username to block..."
                className="flex-1 min-h-[42px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white"
              />
              <Button type="submit" variant="danger" size="sm">Block</Button>
            </form>
            {blocks.length === 0 ? (
              <p className="text-xs text-slate-400">No blocked accounts. Blocked players are hidden from your leaderboards and team invites.</p>
            ) : (
              blocks.map((b) => (
                <div key={b.user_id} className="flex items-center justify-between text-xs bg-[#050b18] rounded-xl px-3 py-2">
                  <span className="text-white">{b.username}</span>
                  <Button size="sm" variant="secondary" onClick={async () => { await api.unblockUser(b.user_id); await loadBlocks(); }}>Unblock</Button>
                </div>
              ))
            )}
          </div>

          <form onSubmit={handleReport} className="eb-panel rounded-2xl p-5 flex flex-col gap-3">
            <div className="flex items-center gap-2">
              <Flag className="w-5 h-5 text-amber-300" />
              <h2 className="font-display text-lg font-bold text-white">Submit Safety / Content Report</h2>
            </div>
            <select
              value={reportTargetType}
              onChange={(e) => setReportTargetType(e.target.value)}
              className="min-h-[42px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white"
            >
              <option value="player">Player</option>
              <option value="team">Team</option>
              <option value="mission">Mission / Location Safety</option>
              <option value="treasure">Treasure Clue</option>
            </select>
            <input
              required
              value={reportTargetId}
              onChange={(e) => setReportTargetId(e.target.value)}
              placeholder="Username or item ID..."
              className="min-h-[42px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white"
            />
            <input
              required
              minLength={3}
              value={reportReason}
              onChange={(e) => setReportReason(e.target.value)}
              placeholder="Reason (e.g., unsafe lighting, harassment, spam)..."
              className="min-h-[42px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white"
            />
            <Button type="submit" variant="gold" size="sm">Submit Report to Moderators</Button>
          </form>
        </div>
      )}

      {/* Discover Treasure Modal */}
      <Modal
        open={Boolean(selectedTreasure)}
        onClose={() => setSelectedTreasure(null)}
        titleId="discover-treasure-title"
        title={selectedTreasure ? `Discover: ${selectedTreasure.title}` : 'Discover Treasure'}
      >
        {selectedTreasure && (
          <div className="flex flex-col gap-4 text-sm text-slate-200">
            <p className="text-xs text-slate-300 leading-relaxed">{selectedTreasure.clue_text}</p>
            {selectedTreasure.requires_qr && (
              <div className="flex flex-col gap-1.5">
                <label htmlFor="treasure-qr" className="text-xs text-slate-300 flex items-center gap-1.5">
                  <QrCode className="w-3.5 h-3.5" /> Collectible QR Validation Code
                </label>
                <input
                  id="treasure-qr"
                  value={treasureQr}
                  onChange={(e) => setTreasureQr(e.target.value)}
                  placeholder="Enter QR code..."
                  className="min-h-[42px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 font-mono text-sm text-white"
                />
                {selectedTreasure.dev_qr_demo && (
                  <span className="text-[11px] font-mono text-amber-200/80">
                    Dev sandbox QR: {selectedTreasure.dev_qr_demo}
                  </span>
                )}
              </div>
            )}
            <div className="flex flex-wrap gap-2 justify-end">
              <Button type="button" disabled={discovering} onClick={() => void handleDiscoverTreasure(false)}>
                <Navigation className="w-3.5 h-3.5" /> Check In GPS
              </Button>
              {treasureData?.dev_simulation_enabled && (
                <Button type="button" variant="gold" disabled={discovering} onClick={() => void handleDiscoverTreasure(true)}>
                  <Sparkles className="w-3.5 h-3.5" /> Dev Simulate Proximity
                </Button>
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
