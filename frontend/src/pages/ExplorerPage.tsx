import React, { useCallback, useEffect, useState } from 'react';
import {
  Globe2,
  Map as MapIcon,
  Navigation,
  Search,
  ShieldAlert,
  ShieldCheck,
  Clock,
  CheckCircle2,
  Play,
} from 'lucide-react';
import { EarthGlobe3D } from '../components/globe/EarthGlobe3D';
import { EarthMap2D } from '../components/map/EarthMap2D';
import { MissionRunnerModal } from '../components/missions/MissionRunnerModal';
import { Badge, Button, EmptyState, ErrorBanner, Modal } from '../components/ui/Primitives';
import { useToast } from '../contexts/ToastContext';
import { api } from '../services/api';
import type { Mission, WorldLocation } from '../types';

const CATEGORIES = ['All', 'Discovery', 'Historical', 'Sponsored', 'Geography', 'Team', 'Photography'];
const DIFFICULTIES = ['All', 'easy', 'medium', 'hard'];

export function ExplorerPage() {
  const toast = useToast();
  const [viewMode, setViewMode] = useState<'map' | 'globe'>('map');
  const [missions, setMissions] = useState<Mission[]>([]);
  const [locations, setLocations] = useState<WorldLocation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [category, setCategory] = useState('All');
  const [difficulty, setDifficulty] = useState('All');
  const [search, setSearch] = useState('');
  const [sponsoredOnly, setSponsoredOnly] = useState(false);

  // Privacy-first approximate location
  const [playerCoords, setPlayerCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [locModalOpen, setLocModalOpen] = useState(false);

  // Mission briefing modal & Phase 2 Mission Runner
  const [selected, setSelected] = useState<Mission | null>(null);
  const [accepting, setAccepting] = useState(false);
  const [runnerMissionId, setRunnerMissionId] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const [mList, lList] = await Promise.all([
        api.missions({
          category: category === 'All' ? undefined : category,
          difficulty: difficulty === 'All' ? undefined : difficulty,
          sponsored_only: sponsoredOnly,
          search: search.trim() || undefined,
          lat: playerCoords?.lat,
          lng: playerCoords?.lng,
        }),
        api.locations('mumbai'),
      ]);
      setMissions(mList);
      setLocations(lList);
    } catch (err: any) {
      setError(err?.message || 'Could not load Earth Explorer data.');
    } finally {
      setLoading(false);
    }
  }, [category, difficulty, sponsoredOnly, search, playerCoords]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const requestApproximateLocation = () => {
    setLocModalOpen(false);
    if (!navigator.geolocation) {
      toast.push('Geolocation is not supported in this browser.', 'error');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        // Round to ~440m grid locally before displaying or sending to API
        const approxLat = Math.round(pos.coords.latitude / 0.004) * 0.004;
        const approxLng = Math.round(pos.coords.longitude / 0.004) * 0.004;
        setPlayerCoords({ lat: approxLat, lng: approxLng });
        try {
          await api.updateProfile({
            location_sharing_opt_in: true,
            approx_lat: approxLat,
            approx_lng: approxLng,
          });
        } catch {
          // non-fatal
        }
        toast.push('Approximate location enabled (~400m privacy grid). Distances updated.', 'success');
      },
      () => {
        toast.push('Location permission declined. Showing Mumbai pilot center.', 'info');
      },
      { enableHighAccuracy: false, timeout: 8000 }
    );
  };

  const handleAcceptMission = async (mission: Mission) => {
    setAccepting(true);
    try {
      const res = await api.acceptMission(mission.id);
      const achText = res.unlocked_achievements?.length
        ? ` Unlocked: ${res.unlocked_achievements.map((a) => a.title).join(', ')}!`
        : '';
      toast.push(`${res.message}${achText}`, 'success');
      setSelected(null);
      window.setTimeout(() => setRunnerMissionId(mission.id), 40);
      await loadData();
    } catch (err: any) {
      toast.push(err?.message || 'Unable to accept mission.', 'error');
    } finally {
      setAccepting(false);
    }
  };

  return (
    <div className="flex flex-col gap-5 eb-fade-up">
      {/* Header bar */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <Badge tone="cyan">Mumbai Pilot Arena</Badge>
            <Badge tone="slate">Pilot Seed Data</Badge>
          </div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Earth Explorer
          </h1>
          <p className="text-sm text-slate-300 mt-0.5">
            Inspect candidate public zones, safety exclusion areas, and mission briefings.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-xl border border-sky-300/25 bg-[#050b18] p-1">
            <button
              type="button"
              onClick={() => setViewMode('globe')}
              aria-pressed={viewMode === 'globe'}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium inline-flex items-center gap-1.5 ${
                viewMode === 'globe' ? 'bg-cyan-400/20 text-cyan-200' : 'text-slate-300 hover:text-white'
              }`}
            >
              <Globe2 className="w-3.5 h-3.5" /> 3D Globe
            </button>
            <button
              type="button"
              onClick={() => setViewMode('map')}
              aria-pressed={viewMode === 'map'}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium inline-flex items-center gap-1.5 ${
                viewMode === 'map' ? 'bg-cyan-400/20 text-cyan-200' : 'text-slate-300 hover:text-white'
              }`}
            >
              <MapIcon className="w-3.5 h-3.5" /> 2D Map
            </button>
          </div>

          <Button type="button" variant="secondary" size="sm" onClick={() => setLocModalOpen(true)}>
            <Navigation className="w-3.5 h-3.5 text-cyan-300" />
            {playerCoords ? 'Approx Location On' : 'Use Approx Location'}
          </Button>
        </div>
      </div>

      {/* Filters */}
      <search className="eb-panel rounded-2xl p-4">
        <div className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
            <input
              type="search"
              aria-label="Search missions"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search missions (e.g., Marine Drive, Detective, Fort)..."
              className="w-full min-h-[42px] rounded-xl bg-[#050b18] border border-sky-300/25 pl-9 pr-3 text-sm text-white focus:border-cyan-300 focus:outline-none"
            />
          </div>
          <select
            aria-label="Filter by category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="min-h-[42px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white"
          >
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>{c === 'All' ? 'All Categories' : c}</option>
            ))}
          </select>
          <select
            aria-label="Filter by difficulty"
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value)}
            className="min-h-[42px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white"
          >
            {DIFFICULTIES.map((d) => (
              <option key={d} value={d}>
                {d === 'All' ? 'All Difficulties' : d.charAt(0).toUpperCase() + d.slice(1)}
              </option>
            ))}
          </select>
          <label className="inline-flex items-center gap-2 text-xs text-slate-200 px-2 cursor-pointer">
            <input
              type="checkbox"
              checked={sponsoredOnly}
              onChange={(e) => setSponsoredOnly(e.target.checked)}
              className="w-4 h-4"
            />
            Sponsored only
          </label>
        </div>
      </search>

      {error && <ErrorBanner message={error} onRetry={loadData} />}

      {/* Main Split View: Map/Globe + Mission List */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-7 h-[460px] lg:h-[580px] rounded-2xl overflow-hidden eb-panel">
          {viewMode === 'globe' ? (
            <EarthGlobe3D
              onSelectMumbai={() => {
                setViewMode('map');
                toast.push('Focused on Mumbai Pilot Arena (5 candidate zones, 2 exclusion zones).', 'info');
              }}
            />
          ) : (
            <EarthMap2D
              missions={missions}
              locations={locations}
              playerApproxCoords={playerCoords}
              selectedMissionId={selected?.id || null}
              onSelectMission={(m) => setSelected(m)}
            />
          )}
        </div>

        <div className="lg:col-span-5 flex flex-col gap-3 max-h-[580px] overflow-y-auto pr-1">
          {loading ? (
            <div className="eb-panel rounded-2xl p-6 text-sm text-slate-300">Loading missions...</div>
          ) : missions.length === 0 ? (
            <EmptyState
              icon={<Search className="w-5 h-5" />}
              title="No matching missions"
              description="Try clearing your category, difficulty, or search filter."
              action={
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    setCategory('All');
                    setDifficulty('All');
                    setSearch('');
                    setSponsoredOnly(false);
                  }}
                >
                  Reset Filters
                </Button>
              }
            />
          ) : (
            missions.map((m) => (
              <button
                key={m.id}
                type="button"
                onClick={() => setSelected(m)}
                className={`text-left eb-panel eb-panel-hover rounded-2xl p-4 w-full transition-all ${
                  selected?.id === m.id ? 'border-cyan-300/80 bg-[#102446]' : ''
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                  <div className="flex items-center gap-1.5">
                    <Badge tone={m.is_sponsored ? 'gold' : 'cyan'}>
                      {m.is_sponsored ? 'SPONSORED' : m.category}
                    </Badge>
                    {m.attempt_status === 'accepted' && <Badge tone="emerald">Accepted</Badge>}
                  </div>
                  <span className="font-mono text-xs font-semibold text-amber-300">+{m.reward_xp} XP</span>
                </div>
                <h2 className="font-display font-semibold text-base text-white">{m.title}</h2>
                <p className="mt-1 text-xs text-slate-300 line-clamp-2">{m.description}</p>
                <div className="mt-2.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-400">
                  <span>{m.location?.zone_name || 'Mumbai'}</span>
                  <span className="capitalize">{m.difficulty}</span>
                  <span className="inline-flex items-center gap-1">
                    <Clock className="w-3 h-3" /> {m.estimated_minutes} min
                  </span>
                  {m.distance_km !== null && (
                    <span className="font-mono text-cyan-200">{m.distance_km} km away</span>
                  )}
                </div>
              </button>
            ))
          )}
        </div>
      </div>

      {/* Mission Briefing Modal */}
      <Modal
        open={Boolean(selected)}
        onClose={() => setSelected(null)}
        titleId="mission-briefing-title"
        title={selected?.title || 'Mission Briefing'}
      >
        {selected && (
          <div className="flex flex-col gap-4">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={selected.is_sponsored ? 'gold' : 'cyan'}>
                {selected.is_sponsored ? 'SPONSORED EXAMPLE' : selected.category}
              </Badge>
              <Badge tone="slate">{selected.difficulty}</Badge>
              <span className="font-mono text-xs text-amber-300 font-semibold">+{selected.reward_xp} XP</span>
              <span className="text-xs text-slate-400">· ~{selected.estimated_minutes} min</span>
            </div>

            <p className="text-sm text-slate-200 leading-relaxed">{selected.description}</p>

            <div className="rounded-xl bg-[#050b18] border border-sky-300/20 p-3.5 text-xs space-y-1.5">
              <div><strong className="text-cyan-200">Location (Candidate):</strong> {selected.location?.name}</div>
              <div><strong className="text-cyan-200">Instructions:</strong> {selected.instructions}</div>
              <div><strong className="text-cyan-200">Verification:</strong> {selected.verification_method} — {selected.completion_conditions}</div>
              {selected.location?.accessibility_notes && (
                <div><strong className="text-cyan-200">Accessibility:</strong> {selected.location.accessibility_notes}</div>
              )}
            </div>

            <div className="rounded-xl border border-amber-300/35 bg-amber-950/25 p-3.5 text-xs text-amber-100 flex gap-2.5">
              <ShieldAlert className="w-4 h-4 text-amber-300 shrink-0 mt-0.5" />
              <div>
                <strong>Safety Guidance:</strong> {selected.safety_guidance}
              </div>
            </div>

            <div className="text-[11px] font-mono text-slate-400">
              Status: {selected.status} · Origin: {selected.data_origin} (requires human safety sign-off before public launch)
            </div>

            <div className="flex flex-wrap items-center justify-end gap-2 pt-2">
              <Button type="button" variant="secondary" onClick={() => setSelected(null)}>
                Close
              </Button>
              {selected.attempt_status === 'verified' ? (
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => {
                    const id = selected.id;
                    setSelected(null);
                    setRunnerMissionId(id);
                  }}
                >
                  <CheckCircle2 className="w-4 h-4 text-emerald-300" />
                  Completed (View Stages)
                </Button>
              ) : selected.attempt_status ? (
                <Button
                  type="button"
                  onClick={() => {
                    const id = selected.id;
                    setSelected(null);
                    setRunnerMissionId(id);
                  }}
                >
                  <Play className="w-4 h-4" />
                  {selected.attempt_status === 'pending_review' ? 'View Pending Review' : 'Play Mission'}
                </Button>
              ) : (
                <Button type="button" onClick={() => handleAcceptMission(selected)} disabled={accepting}>
                  {accepting ? 'Accepting...' : 'Accept & Play Mission'}
                </Button>
              )}
            </div>
          </div>
        )}
      </Modal>

      {/* Phase 2 Multi-Stage Mission Runner */}
      <MissionRunnerModal
        missionId={runnerMissionId}
        open={Boolean(runnerMissionId)}
        onClose={() => setRunnerMissionId(null)}
        onUpdated={() => void loadData()}
      />

      {/* Transparent Location Permission Explanation Modal */}
      <Modal
        open={locModalOpen}
        onClose={() => setLocModalOpen(false)}
        titleId="location-permission-title"
        title="Location Privacy Notice"
      >
        <div className="flex flex-col gap-4 text-sm text-slate-200">
          <div className="flex items-start gap-3">
            <ShieldCheck className="w-5 h-5 text-cyan-300 shrink-0 mt-0.5" />
            <p className="leading-relaxed">
              EARTHBOUND only requests your approximate location to calculate distances to nearby public missions.
              We round coordinates to a <strong>~400m grid</strong>, never track you in the background, and never
              expose your precise location to other players or advertisers.
            </p>
          </div>
          <div className="flex flex-wrap justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" autoFocus onClick={() => setLocModalOpen(false)}>
              Not now
            </Button>
            <Button type="button" onClick={requestApproximateLocation}>
              Allow Approximate Location
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
