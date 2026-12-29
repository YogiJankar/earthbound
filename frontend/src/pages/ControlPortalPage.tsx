import React, { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Camera,
  Database,
  Flag,
  Lock,
  MapPin,
  Megaphone,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../contexts/ToastContext';
import type { ControlCampaignItem, ControlOverview, EvidenceQueueItem, HealthStatus, ReportQueueItem } from '../types';
import { Badge, Button, EmptyState, ErrorBanner } from '../components/ui/Primitives';

type ControlTab = 'overview' | 'ai' | 'governance' | 'analytics';

export function ControlPortalPage() {
  const toast = useToast();
  const [tab, setTab] = useState<ControlTab>('overview');
  const [overview, setOverview] = useState<ControlOverview | null>(null);
  const [evidence, setEvidence] = useState<EvidenceQueueItem[]>([]);
  const [reports, setReports] = useState<ReportQueueItem[]>([]);
  const [campaigns, setCampaigns] = useState<ControlCampaignItem[]>([]);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [forbidden, setForbidden] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Phase 5 state
  const [aiDrafts, setAiDrafts] = useState<any[]>([]);
  const [aiTotalCost, setAiTotalCost] = useState(0);
  const [aiCity, setAiCity] = useState('Mumbai');
  const [aiZone, setAiZone] = useState('Bandra');
  const [aiCategory, setAiCategory] = useState('Discovery');
  const [aiDifficulty, setAiDifficulty] = useState('easy');
  const [aiTheme, setAiTheme] = useState('');
  const [aiXp, setAiXp] = useState(180);
  const [aiBusy, setAiBusy] = useState(false);

  const [missions, setMissions] = useState<any[]>([]);
  const [locations, setLocations] = useState<any[]>([]);
  const [citySlug, setCitySlug] = useState('');
  const [cityName, setCityName] = useState('');
  const [cityLat, setCityLat] = useState(18.5204);
  const [cityLng, setCityLng] = useState(73.8567);

  const [analytics, setAnalytics] = useState<any | null>(null);

  const load = useCallback(async () => {
    setError(null);
    setForbidden(false);
    try {
      const h = await api.health();
      setHealth(h);
      const [ov, ev, reps, camps, aiRes, ms, locs, an] = await Promise.all([
        api.controlOverview(),
        api.controlEvidence(),
        api.controlReports(),
        api.controlCampaigns(),
        api.aiDrafts(),
        api.controlMissions(),
        api.controlLocations(),
        api.controlAnalytics(),
      ]);
      setOverview(ov);
      setEvidence(ev);
      setReports(reps);
      setCampaigns(camps);
      setAiDrafts(aiRes.drafts);
      setAiTotalCost(aiRes.total_estimated_cost_usd);
      setMissions(ms);
      setLocations(locs);
      setAnalytics(an);
    } catch (err: any) {
      if (err?.status === 403) {
        setForbidden(true);
      } else {
        setError(err?.message || 'Unable to load Control overview.');
      }
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleGenerateAI = async (e: React.FormEvent) => {
    e.preventDefault();
    setAiBusy(true);
    try {
      const res = await api.generateAiDraft({
        city_name: aiCity,
        zone_name: aiZone,
        category: aiCategory,
        difficulty: aiDifficulty,
        age_suitability: 'all_ages',
        duration_minutes: 25,
        reward_xp: Number(aiXp),
        participant_count: 1,
        theme: aiTheme,
      });
      setAiTheme('');
      toast.push(
        res.safety_warnings.length
          ? `Draft generated with ${res.safety_warnings.length} safety warning(s). Review required.`
          : 'Safe AI mission draft queued for human approval.',
        res.safety_warnings.length ? 'info' : 'success'
      );
      await load();
    } catch (err: any) {
      toast.push(err?.message || 'Generation failed.', 'error');
    } finally {
      setAiBusy(false);
    }
  };

  if (forbidden) {
    return (
      <EmptyState
        icon={<Lock className="w-6 h-6" />}
        title="RBAC Restricted — EARTHBOUND Control"
        description="This administration platform requires an authorised staff role (super_admin, platform_admin, content_moderator, mission_manager, advertiser_manager, etc.). Sign in with admin@earthbound.dev / EarthboundDev!2026 to test Phase 5 Admin & AI tools."
      />
    );
  }

  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!overview) return <div className="eb-panel rounded-2xl p-6 text-sm text-slate-300">Loading Control telemetry...</div>;

  const m = overview.metrics;
  const tabs: Array<{ id: ControlTab; label: string; icon: React.ReactNode }> = [
    { id: 'overview', label: 'Operations & Queues', icon: <ShieldCheck className="w-4 h-4" /> },
    { id: 'ai', label: 'AI Mission Studio', icon: <Sparkles className="w-4 h-4" /> },
    { id: 'governance', label: 'Missions & Cities', icon: <MapPin className="w-4 h-4" /> },
    { id: 'analytics', label: 'Analytics & Risk', icon: <BarChart3 className="w-4 h-4" /> },
  ];

  return (
    <div className="flex flex-col gap-6 eb-fade-up">
      <div>
        <div className="flex flex-wrap items-center gap-2 mb-1">
          <Badge tone="cyan">EARTHBOUND CONTROL</Badge>
          <Badge tone="emerald">RBAC Authorised</Badge>
          <Badge tone="gold">Phase 5 Admin & AI Live</Badge>
        </div>
        <h1 className="font-display text-2xl sm:text-3xl font-bold text-white tracking-tight">
          Platform Operations, Governance & AI Studio
        </h1>
        <p className="text-xs text-slate-300 mt-1">{overview.data_integrity_note}</p>
      </div>

      {/* Sub-navigation */}
      <div className="flex flex-wrap gap-2 border-b border-sky-300/20 pb-3" role="tablist">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            onClick={() => setTab(t.id)}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium ${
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

      {/* ---------- OVERVIEW & QUEUES TAB ---------- */}
      {tab === 'overview' && (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
            <MetricCard label="Registered Players" value={m.total_players} sub={`${m.verified_players} verified`} />
            <MetricCard label="Candidate Zones" value={m.candidate_locations} sub={`${m.exclusion_zones} exclusions`} />
            <MetricCard label="Mission Accepts" value={m.mission_attempts} sub={`${m.total_missions} total missions`} />
            <MetricCard label="Evidence Queue" value={m.pending_evidence_reviews ?? 0} sub="Photo moderation" />
            <MetricCard label="Fraud Flags" value={m.flagged_attempts_count ?? 0} sub="Manual review only" />
          </div>

          <section className="eb-panel rounded-2xl p-5">
            <div className="flex items-center gap-2 mb-4">
              <Camera className="w-5 h-5 text-amber-300" />
              <h2 className="font-display text-lg font-bold text-white">Photo Evidence Moderation Queue</h2>
            </div>
            {evidence.length === 0 ? (
              <p className="text-xs text-slate-400">No photo evidence submissions yet.</p>
            ) : (
              <div className="flex flex-col gap-3">
                {evidence.map((ev) => (
                  <div key={ev.id} className="rounded-xl bg-[#050b18] border border-sky-300/20 p-4 flex flex-wrap items-center justify-between gap-3">
                    <div className="text-xs">
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-sm text-white">{ev.mission_title}</span>
                        <Badge tone={ev.review_status === 'approved' ? 'emerald' : ev.review_status === 'rejected' ? 'rose' : 'gold'}>{ev.review_status}</Badge>
                      </div>
                      <p className="text-slate-400 mt-1">{ev.caption || 'No caption'}</p>
                    </div>
                    {ev.review_status === 'pending_review' && (
                      <div className="flex gap-2">
                        <Button size="sm" variant="secondary" onClick={async () => { await api.reviewEvidence(ev.id, 'approved'); toast.push('Evidence approved.', 'success'); await load(); }}>Approve & Award XP</Button>
                        <Button size="sm" variant="danger" onClick={async () => { await api.reviewEvidence(ev.id, 'rejected'); toast.push('Evidence rejected.', 'info'); await load(); }}>Reject</Button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <section className="lg:col-span-2 eb-panel rounded-2xl p-5 space-y-4">
              <div className="flex items-center gap-2">
                <Megaphone className="w-5 h-5 text-amber-300" />
                <h2 className="font-display text-lg font-bold text-white">Campaign & Advertiser Queues</h2>
              </div>
              {campaigns.map((c) => (
                <div key={c.id} className="rounded-xl bg-[#050b18] border border-sky-300/20 p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
                  <div>
                    <strong className="text-white text-sm">{c.name}</strong> <Badge tone={c.status === 'active' ? 'emerald' : c.status === 'approved_awaiting_payment' ? 'gold' : 'cyan'}>{c.status.replace(/_/g, ' ')}</Badge>
                    <p className="text-slate-400 mt-0.5">{c.brand_name} · ₹{c.budget_inr.toLocaleString('en-IN')}</p>
                  </div>
                  {c.status === 'pending_review' && (
                    <div className="flex gap-2">
                      <Button size="sm" variant="secondary" onClick={async () => { await api.reviewCampaign(c.id, 'approved_awaiting_payment'); toast.push('Approved for payment.', 'success'); await load(); }}>Approve</Button>
                      <Button size="sm" variant="danger" onClick={async () => { await api.reviewCampaign(c.id, 'rejected'); toast.push('Rejected.', 'info'); await load(); }}>Reject</Button>
                    </div>
                  )}
                </div>
              ))}
              {overview.advertiser_applications.map((a) => (
                <div key={a.id} className="rounded-xl bg-[#050b18] border border-sky-300/20 p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
                  <div>
                    <strong className="text-white text-sm">{a.brand_name}</strong> <Badge tone={a.status === 'approved' ? 'emerald' : 'gold'}>{a.status}</Badge>
                    <p className="text-slate-400">{a.company_name} · {a.is_agency_applicant ? 'Agency' : 'Brand'}</p>
                  </div>
                  <div className="flex gap-2">
                    <Button size="sm" variant="secondary" onClick={async () => { await api.updateAdvertiserStatus(a.id, 'approved'); toast.push('Advertiser approved.', 'success'); await load(); }}>Approve</Button>
                    <Button size="sm" variant="danger" onClick={async () => { await api.updateAdvertiserStatus(a.id, 'rejected'); toast.push('Advertiser rejected.', 'info'); await load(); }}>Reject</Button>
                  </div>
                </div>
              ))}
              {campaigns.length === 0 && overview.advertiser_applications.length === 0 && (
                <p className="text-xs text-slate-400">No pending campaign or advertiser items.</p>
              )}
            </section>

            <section className="eb-panel rounded-2xl p-5 flex flex-col gap-4">
              <div className="flex items-center gap-2">
                <Database className="w-5 h-5 text-amber-300" />
                <h2 className="font-display text-lg font-bold text-white">Integration Status</h2>
              </div>
              {health && (
                <div className="space-y-2 text-xs">
                  <div className="flex justify-between py-1.5 border-b border-white/10">
                    <span className="text-slate-400">Active Phase</span>
                    <span className="font-mono text-cyan-300">{health.phase}</span>
                  </div>
                  <div className="flex justify-between py-1.5 border-b border-white/10">
                    <span className="text-slate-400">Database</span>
                    <span className="font-mono text-emerald-300">{health.database.engine}</span>
                  </div>
                  {Object.entries(health.integrations).map(([k, v]) => (
                    <div key={k} className="flex justify-between gap-2 py-1.5 border-b border-white/10">
                      <span className="text-slate-400 capitalize">{k.replace(/_/g, ' ')}</span>
                      <span className="font-mono text-slate-200 text-right">{v}</span>
                    </div>
                  ))}
                </div>
              )}
              <div className="rounded-xl bg-[#050b18] border border-sky-300/15 p-3 text-xs text-slate-300">
                <strong className="text-white block mb-1">Revenue (Honest Live Metric)</strong>
                {m.revenue_note}
              </div>
            </section>
          </div>

          <section className="eb-panel rounded-2xl p-5">
            <div className="flex items-center gap-2 mb-3">
              <Flag className="w-4 h-4 text-amber-300" />
              <h2 className="font-display text-base font-bold text-white">Safety & Content Reports</h2>
            </div>
            {reports.length === 0 ? (
              <p className="text-xs text-slate-400">No reports filed.</p>
            ) : (
              reports.map((r) => (
                <div key={r.id} className="rounded-xl bg-[#050b18] border border-sky-300/20 p-3 flex flex-wrap items-center justify-between gap-2 text-xs mb-2">
                  <span><strong>{r.target_type}</strong>: {r.reason} <Badge tone="gold" className="ml-1">{r.status}</Badge></span>
                  {r.status === 'pending_review' && (
                    <div className="flex gap-2">
                      <Button size="sm" variant="secondary" onClick={async () => { await api.reviewReport(r.id, 'actioned'); await load(); }}>Action</Button>
                      <Button size="sm" variant="danger" onClick={async () => { await api.reviewReport(r.id, 'dismissed'); await load(); }}>Dismiss</Button>
                    </div>
                  )}
                </div>
              ))
            )}
          </section>

          <section className="eb-panel rounded-2xl p-5">
            <div className="flex items-center gap-2 mb-3">
              <Activity className="w-4 h-4 text-cyan-300" />
              <h2 className="font-display text-base font-bold text-white">Recent Audit Trail</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-white/10 text-slate-400">
                    <th className="py-2 pr-4">Action</th>
                    <th className="py-2 pr-4">Resource</th>
                    <th className="py-2">Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {overview.recent_audit_logs.map((log) => (
                    <tr key={log.id} className="border-b border-white/5 text-slate-200">
                      <td className="py-2 pr-4 font-mono text-cyan-200">{log.action}</td>
                      <td className="py-2 pr-4">{log.resource_type}</td>
                      <td className="py-2 text-slate-400 font-mono">{new Date(log.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}

      {/* ---------- AI MISSION STUDIO TAB ---------- */}
      {tab === 'ai' && (
        <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
          <form onSubmit={handleGenerateAI} className="lg:col-span-2 eb-panel rounded-2xl p-5 flex flex-col gap-3">
            <div className="flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-cyan-300" />
              <h2 className="font-display text-base font-bold text-white">Generate Mission Draft</h2>
            </div>
            <p className="text-[11px] text-amber-200/90 leading-relaxed">
              Safety Gate Active: AI drafts NEVER auto-publish. Every draft runs keyword + exclusion-zone screening and requires human admin approval.
            </p>
            <input required value={aiCity} onChange={(e) => setAiCity(e.target.value)} placeholder="City" className="min-h-[40px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white" />
            <select value={aiZone} onChange={(e) => setAiZone(e.target.value)} className="min-h-[40px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white">
              <option>Marine Drive</option>
              <option>Fort</option>
              <option>Bandra</option>
              <option>Powai</option>
              <option>Thane</option>
            </select>
            <div className="grid grid-cols-2 gap-2">
              <select value={aiCategory} onChange={(e) => setAiCategory(e.target.value)} className="min-h-[40px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-xs text-white">
                <option>Discovery</option>
                <option>Historical</option>
                <option>Geography</option>
                <option>Photography</option>
                <option>Puzzle</option>
              </select>
              <select value={aiDifficulty} onChange={(e) => setAiDifficulty(e.target.value)} className="min-h-[40px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-xs text-white">
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
            <input type="number" min={50} max={500} value={aiXp} onChange={(e) => setAiXp(Number(e.target.value))} aria-label="Reward XP" className="min-h-[40px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white" />
            <input required minLength={3} value={aiTheme} onChange={(e) => setAiTheme(e.target.value)} placeholder="Theme (e.g., Sunset Architecture)" className="min-h-[40px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-sm text-white" />
            <Button type="submit" disabled={aiBusy}>{aiBusy ? 'Generating...' : 'Generate Draft for Review'}</Button>
            <div className="text-[11px] font-mono text-slate-400">
              Total Drafts: {aiDrafts.length} · Est. AI Cost: ${aiTotalCost.toFixed(4)}
            </div>
          </form>

          <div className="lg:col-span-3 flex flex-col gap-4">
            {aiDrafts.length === 0 ? (
              <div className="eb-panel rounded-2xl p-6 text-sm text-slate-400">
                No AI drafts generated yet. Try generating a safe theme (e.g., &ldquo;Coastal Heritage&rdquo;) or test the safety gate with an unsafe phrase (e.g., &ldquo;railway trespass&rdquo;).
              </div>
            ) : (
              aiDrafts.map((d) => (
                <article key={d.id} className="eb-panel rounded-2xl p-5 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="font-display text-base font-bold text-white">{d.generated_payload?.title}</h3>
                    <div className="flex gap-1.5">
                      <Badge tone={d.safety_status === 'approved' ? 'emerald' : d.safety_status === 'rejected' ? 'rose' : 'gold'}>
                        {d.safety_status}
                      </Badge>
                      <Badge tone="slate">{d.provider}</Badge>
                    </div>
                  </div>
                  <p className="text-xs text-slate-300">{d.generated_payload?.story}</p>
                  <p className="text-[11px] text-cyan-200">Safety: {d.generated_payload?.safety_considerations}</p>
                  {d.safety_warnings?.length > 0 && (
                    <div className="rounded-lg border border-rose-400/40 bg-rose-950/30 px-3 py-2 text-xs text-rose-100 flex items-center gap-2">
                      <AlertTriangle className="w-4 h-4 shrink-0" />
                      <span>Blocked by safety scan: {d.safety_warnings.join(', ')}</span>
                    </div>
                  )}
                  {d.safety_status === 'pending_review' && (
                    <div className="flex gap-2 pt-2">
                      <Button
                        size="sm"
                        variant="secondary"
                        disabled={!d.geo_valid || d.safety_warnings?.some((w: string) => w.startsWith('unsafe_keyword:'))}
                        onClick={async () => {
                          try {
                            const res = await api.approveAiDraft(d.id);
                            toast.push(`Published mission: ${res.mission_title}`, 'success');
                            await load();
                          } catch (err: any) {
                            toast.push(err?.message || 'Blocked by safety gate.', 'error');
                          }
                        }}
                      >
                        Approve & Publish Mission
                      </Button>
                      <Button
                        size="sm"
                        variant="danger"
                        onClick={async () => {
                          await api.rejectAiDraft(d.id);
                          toast.push('Draft rejected.', 'info');
                          await load();
                        }}
                      >
                        Reject
                      </Button>
                    </div>
                  )}
                </article>
              ))
            )}
          </div>
        </div>
      )}

      {/* ---------- MISSIONS & CITIES GOVERNANCE TAB ---------- */}
      {tab === 'governance' && (
        <div className="flex flex-col gap-6">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              try {
                await api.createCity({ slug: citySlug, name: cityName, country_code: 'IN', center_lat: Number(cityLat), center_lng: Number(cityLng), is_pilot_active: false });
                toast.push(`City added: ${cityName}`, 'success');
                setCitySlug('');
                setCityName('');
                await load();
              } catch (err: any) {
                toast.push(err?.message || 'Failed to add city.', 'error');
              }
            }}
            className="eb-panel rounded-2xl p-5 flex flex-col gap-3"
          >
            <h2 className="font-display text-base font-bold text-white">Add Expansion City (Zero Code Rewrite)</h2>
            <div className="grid grid-cols-1 sm:grid-cols-5 gap-2">
              <input required value={citySlug} onChange={(e) => setCitySlug(e.target.value)} placeholder="slug (e.g. pune)" className="min-h-[40px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-xs text-white" />
              <input required value={cityName} onChange={(e) => setCityName(e.target.value)} placeholder="City Name" className="min-h-[40px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-xs text-white" />
              <input required type="number" step="0.0001" value={cityLat} onChange={(e) => setCityLat(Number(e.target.value))} placeholder="Lat" className="min-h-[40px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-xs text-white" />
              <input required type="number" step="0.0001" value={cityLng} onChange={(e) => setCityLng(Number(e.target.value))} placeholder="Lng" className="min-h-[40px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3 text-xs text-white" />
              <Button type="submit" size="sm">Add City</Button>
            </div>
          </form>

          <section className="eb-panel rounded-2xl p-5">
            <h2 className="font-display text-base font-bold text-white mb-3">Mission Status Controls</h2>
            <div className="flex flex-col gap-2">
              {missions.map((ms) => (
                <div key={ms.id} className="rounded-xl bg-[#050b18] border border-sky-300/15 p-3 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div>
                    <strong className="text-white">{ms.title}</strong>
                    <span className="text-slate-400 ml-2">{ms.zone_name} · {ms.data_origin}</span>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={ms.status === 'approved' ? 'emerald' : ms.status === 'paused' ? 'rose' : ms.status === 'archived' ? 'slate' : 'cyan'}>{ms.status}</Badge>
                    <Button size="sm" variant="secondary" onClick={async () => { await api.updateMissionStatus(ms.id, 'approved'); toast.push('Mission published.', 'success'); await load(); }}>Publish</Button>
                    <Button size="sm" variant="danger" onClick={async () => { await api.updateMissionStatus(ms.id, 'paused'); toast.push('Mission paused.', 'info'); await load(); }}>Pause</Button>
                    <Button size="sm" variant="secondary" onClick={async () => { const res = await api.duplicateMission(ms.id); toast.push(`Duplicated: ${res.title}`, 'success'); await load(); }}>Duplicate</Button>
                    <Button size="sm" variant="ghost" onClick={async () => { await api.updateMissionStatus(ms.id, 'archived'); toast.push('Mission archived.', 'info'); await load(); }}>Archive</Button>
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="eb-panel rounded-2xl p-5">
            <h2 className="font-display text-base font-bold text-white mb-3">Locations & Safety Exclusion Zones</h2>
            <div className="flex flex-col gap-2">
              {locations.map((loc) => (
                <div key={loc.id} className="rounded-xl bg-[#050b18] border border-sky-300/15 p-3 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div>
                    <strong className="text-white">{loc.name}</strong>
                    <span className="text-slate-400 ml-2">{loc.zone_name} · radius {loc.proximity_radius_m}m</span>
                  </div>
                  <Badge tone={loc.is_exclusion_zone ? 'rose' : loc.safety_status === 'approved' ? 'emerald' : 'gold'}>
                    {loc.is_exclusion_zone ? 'Restricted Exclusion' : loc.safety_status}
                  </Badge>
                </div>
              ))}
            </div>
          </section>
        </div>
      )}

      {/* ---------- ANALYTICS & RISK TAB ---------- */}
      {tab === 'analytics' && analytics && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="eb-panel rounded-2xl p-5 space-y-3">
            <h2 className="font-display text-base font-bold text-white">Platform & AI Operational Analytics</h2>
            <div className="text-xs space-y-2">
              <div className="flex justify-between py-1.5 border-b border-white/10"><span>Configured Cities</span><strong className="font-mono text-cyan-200">{analytics.cities_count}</strong></div>
              <div className="flex justify-between py-1.5 border-b border-white/10"><span>Total Mission Attempts</span><strong className="font-mono text-white">{analytics.total_attempts}</strong></div>
              <div className="flex justify-between py-1.5 border-b border-white/10"><span>AI Drafts Generated</span><strong className="font-mono text-white">{analytics.ai_usage.total_drafts}</strong></div>
              <div className="flex justify-between py-1.5 border-b border-white/10"><span>AI Drafts Approved</span><strong className="font-mono text-emerald-300">{analytics.ai_usage.approved_drafts}</strong></div>
              <div className="flex justify-between py-1.5 border-b border-white/10"><span>AI Est. Spend (USD)</span><strong className="font-mono text-amber-300">${analytics.ai_usage.estimated_total_cost_usd}</strong></div>
            </div>
          </div>
          <div className="eb-panel rounded-2xl p-5 space-y-3">
            <h2 className="font-display text-base font-bold text-white">Risk Score Review (Never Auto-Punished)</h2>
            {analytics.risk_accounts.length === 0 ? (
              <p className="text-xs text-slate-400">No elevated player risk scores recorded.</p>
            ) : (
              analytics.risk_accounts.map((ra: any) => (
                <div key={ra.username} className="rounded-xl bg-[#050b18] border border-rose-400/25 p-3 text-xs flex justify-between">
                  <span className="text-white">{ra.username}</span>
                  <Badge tone="rose">Risk {ra.risk_score}</Badge>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function MetricCard({ label, value, sub }: { label: string; value: number; sub: string }) {
  return (
    <div className="eb-panel rounded-2xl p-4">
      <div className="text-xs text-slate-400">{label}</div>
      <div className="font-display text-3xl font-bold text-white mt-1">{value}</div>
      <div className="text-[11px] text-slate-400 mt-1">{sub}</div>
    </div>
  );
}
