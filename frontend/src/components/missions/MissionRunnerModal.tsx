import React, { useCallback, useEffect, useState } from 'react';
import {
  Camera,
  CheckCircle2,
  Clock,
  Navigation,
  QrCode,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Trophy,
} from 'lucide-react';
import { Badge, Button, ErrorBanner, Modal } from '../ui/Primitives';
import { useAuth } from '../../contexts/AuthContext';
import { useToast } from '../../contexts/ToastContext';
import { api } from '../../services/api';
import type { MissionStageItem, MissionStagesPayload } from '../../types';

export function MissionRunnerModal({
  missionId,
  open,
  onClose,
  onUpdated,
}: {
  missionId: string | null;
  open: boolean;
  onClose: () => void;
  onUpdated: () => void;
}) {
  const { refreshUser } = useAuth();
  const toast = useToast();

  const [data, setData] = useState<MissionStagesPayload | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busyStageId, setBusyStageId] = useState<string | null>(null);

  // Per-stage input state
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [captions, setCaptions] = useState<Record<string, string>>({});
  const [imageData, setImageData] = useState<Record<string, string>>({});
  const [celebration, setCelebration] = useState<{ xp: number; achievements: string[] } | null>(null);

  const load = useCallback(async () => {
    if (!missionId || !open) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.missionStages(missionId);
      setData(res);
    } catch (err: any) {
      setError(err?.message || 'Unable to load mission stages.');
    } finally {
      setLoading(false);
    }
  }, [missionId, open]);

  useEffect(() => {
    if (open) {
      setCelebration(null);
      void load();
    }
  }, [open, load]);

  const handleAckSafety = async () => {
    if (!missionId) return;
    try {
      const res = await api.acknowledgeSafety(missionId);
      if (res.unlocked_achievements?.length) {
        toast.push(`Achievement unlocked: ${res.unlocked_achievements.map((a) => a.title).join(', ')}!`, 'success');
        await refreshUser();
      } else {
        toast.push('Safety guidelines acknowledged.', 'success');
      }
      await load();
    } catch (err: any) {
      toast.push(err?.message || 'Could not record safety acknowledgement.', 'error');
    }
  };

  const handleGeoCheckIn = async (stage: MissionStageItem, simulated: boolean) => {
    if (!missionId || !data?.target_location) return;
    setBusyStageId(stage.id);
    setError(null);

    const submitCoords = async (lat: number, lng: number, isSim: boolean) => {
      try {
        const res = await api.submitStage(missionId, stage.id, { lat, lng, is_dev_simulated: isSim });
        toast.push(res.feedback, res.stage_risk_flags.length ? 'info' : 'success');
        if (res.completed) {
          setCelebration({
            xp: res.xp_awarded,
            achievements: res.unlocked_achievements.map((a) => `${a.title} (+${a.xp_bonus} XP)`),
          });
          await refreshUser();
        }
        onUpdated();
        await load();
      } catch (err: any) {
        setError(err?.message || 'Proximity check-in failed.');
      } finally {
        setBusyStageId(null);
      }
    };

    if (simulated) {
      await submitCoords(data.target_location.lat, data.target_location.lng, true);
      return;
    }

    if (!navigator.geolocation) {
      setError('Geolocation is not supported in this browser.');
      setBusyStageId(null);
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => void submitCoords(pos.coords.latitude, pos.coords.longitude, false),
      () => {
        setError('Location permission denied or unavailable.');
        setBusyStageId(null);
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const handleChallengeSubmit = async (stage: MissionStageItem) => {
    if (!missionId) return;
    setBusyStageId(stage.id);
    setError(null);
    try {
      const payload: any = {};
      if (stage.verification_type === 'mcq' || stage.verification_type === 'text_answer') {
        payload.answer = answers[stage.id] || '';
      } else if (stage.verification_type === 'qr') {
        payload.qr_code = answers[stage.id] || '';
      } else if (stage.verification_type === 'image_evidence') {
        payload.image_data_url = imageData[stage.id] || '';
        payload.caption = captions[stage.id] || '';
      }
      const res = await api.submitStage(missionId, stage.id, payload);
      toast.push(res.message, res.stage_risk_flags.length ? 'info' : 'success');
      if (res.completed) {
        setCelebration({
          xp: res.xp_awarded,
          achievements: res.unlocked_achievements.map((a) => `${a.title} (+${a.xp_bonus} XP)`),
        });
      }
      await refreshUser();
      onUpdated();
      await load();
    } catch (err: any) {
      setError(err?.message || 'Submission failed.');
    } finally {
      setBusyStageId(null);
    }
  };

  const handleFileChange = (stageId: string, file: File | null) => {
    if (!file) return;
    if (file.size > 1_000_000) {
      setError('Please choose an image smaller than 1 MB.');
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setImageData((prev) => ({ ...prev, [stageId]: reader.result as string }));
      }
    };
    reader.readAsDataURL(file);
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      titleId="mission-runner-title"
      title={data ? `Play: ${data.mission_title}` : 'Mission Runner'}
    >
      <div className="flex flex-col gap-4 max-h-[75vh] overflow-y-auto pr-1">
        {loading && !data && <div className="text-sm text-slate-300">Loading mission stages...</div>}
        {error && <ErrorBanner message={error} />}

        {celebration && (
          <div className="rounded-2xl border border-emerald-400/50 bg-emerald-950/40 p-4 flex items-start gap-3">
            <Trophy className="w-6 h-6 text-amber-300 shrink-0 mt-0.5" />
            <div>
              <h3 className="font-display font-bold text-emerald-100">
                Mission Verified! +{celebration.xp} XP Awarded
              </h3>
              {celebration.achievements.length > 0 && (
                <p className="text-xs text-emerald-200 mt-1">
                  Unlocked: {celebration.achievements.join(' · ')}
                </p>
              )}
            </div>
          </div>
        )}

        {data && (
          <>
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex items-center gap-2">
                <Badge tone={data.attempt?.status === 'verified' ? 'emerald' : data.attempt?.status === 'pending_review' ? 'gold' : 'cyan'}>
                  {data.attempt?.status || 'accepted'}
                </Badge>
                <span className="font-mono text-amber-300 font-semibold">Reward: +{data.reward_xp} XP</span>
              </div>
              {data.target_location && (
                <span className="text-slate-400 font-mono">
                  Radius: {data.target_location.proximity_radius_m}m
                </span>
              )}
            </div>

            {data.high_value_notice && (
              <div className="rounded-xl border border-amber-300/30 bg-amber-950/20 px-3 py-2 text-xs text-amber-100 flex gap-2">
                <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5 text-amber-300" />
                <span>GPS alone is not enough for this reward. Photo evidence undergoes human moderation before XP payout.</span>
              </div>
            )}

            {/* Risk flags transparency */}
            {data.attempt && data.attempt.risk_flags.length > 0 && (
              <div className="rounded-xl border border-rose-400/40 bg-rose-950/30 px-3 py-2 text-xs text-rose-100">
                <strong>Anti-cheat notice:</strong> {data.attempt.risk_flags.join(', ')} (logged for manual review — not auto-banned).
              </div>
            )}

            {/* Safety Acknowledgement Gate */}
            {data.attempt && !data.attempt.safety_acknowledged && (
              <div className="rounded-xl border border-cyan-300/30 bg-[#050b18] p-3.5 flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-start gap-2.5 text-xs text-slate-200 flex-1">
                  <ShieldCheck className="w-4 h-4 text-cyan-300 shrink-0 mt-0.5" />
                  <span>I will stay on approved public paths, never trespass, and pause before reading my screen.</span>
                </div>
                <Button type="button" size="sm" variant="secondary" onClick={handleAckSafety}>
                  Acknowledge
                </Button>
              </div>
            )}

            {/* Ordered Stages */}
            <div className="flex flex-col gap-3">
              {data.stages.map((st) => {
                const sub = st.submission;
                const verified = sub?.status === 'verified';
                const pending = sub?.status === 'pending_review';
                const rejected = sub?.status === 'rejected';
                const busy = busyStageId === st.id;

                return (
                  <div
                    key={st.id}
                    className={`rounded-2xl border p-4 ${
                      verified
                        ? 'border-emerald-400/40 bg-emerald-950/15'
                        : pending
                          ? 'border-amber-300/40 bg-amber-950/15'
                          : 'border-sky-300/20 bg-[#050b18]/90'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                      <span className="font-display text-sm font-bold text-white">
                        Stage {st.stage_order}: {st.title}
                      </span>
                      {verified && <Badge tone="emerald"><CheckCircle2 className="w-3 h-3" /> Verified</Badge>}
                      {pending && <Badge tone="gold"><Clock className="w-3 h-3" /> Pending Review</Badge>}
                      {rejected && <Badge tone="rose">Resubmit</Badge>}
                      {!sub && <Badge tone="slate">{st.verification_type.replace('_', ' ')}</Badge>}
                    </div>

                    <p className="text-xs text-slate-300 leading-relaxed">{st.prompt_text}</p>
                    {st.hint_text && <p className="text-[11px] text-cyan-200/80 mt-1">Hint: {st.hint_text}</p>}
                    {st.config.dev_demo_hint && (
                      <p className="text-[11px] font-mono text-amber-200/80 mt-1">
                        Dev demo value: {st.config.dev_demo_hint}
                      </p>
                    )}

                    {sub?.feedback && (
                      <p className="mt-2 text-xs text-emerald-200 bg-white/5 rounded-lg px-2.5 py-1.5">
                        {sub.feedback}
                      </p>
                    )}

                    {/* Action controls if not yet verified */}
                    {!verified && !pending && data.attempt?.status !== 'verified' && (
                      <div className="mt-3 pt-3 border-t border-white/10">
                        {st.verification_type === 'geo_proximity' && (
                          <div className="flex flex-wrap gap-2">
                            <Button type="button" size="sm" disabled={busy} onClick={() => handleGeoCheckIn(st, false)}>
                              <Navigation className="w-3.5 h-3.5" />
                              {busy ? 'Checking...' : 'Check In via Browser GPS'}
                            </Button>
                            {data.dev_simulation_enabled && (
                              <Button
                                type="button"
                                size="sm"
                                variant="secondary"
                                disabled={busy}
                                onClick={() => handleGeoCheckIn(st, true)}
                              >
                                <Sparkles className="w-3.5 h-3.5 text-amber-300" />
                                Dev Simulate Proximity
                              </Button>
                            )}
                          </div>
                        )}

                        {st.verification_type === 'mcq' && st.config.options && (
                          <div className="flex flex-col gap-2">
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                              {st.config.options.map((opt) => (
                                <button
                                  key={opt}
                                  type="button"
                                  onClick={() => setAnswers((prev) => ({ ...prev, [st.id]: opt }))}
                                  className={`text-left px-3 py-2 rounded-xl border text-xs transition-colors ${
                                    answers[st.id] === opt
                                      ? 'border-cyan-300 bg-cyan-400/20 text-white'
                                      : 'border-sky-300/20 bg-[#0b162c] text-slate-300 hover:border-sky-300/45'
                                  }`}
                                >
                                  {opt}
                                </button>
                              ))}
                            </div>
                            <div>
                              <Button type="button" size="sm" disabled={busy} onClick={() => handleChallengeSubmit(st)}>
                                {busy ? 'Verifying...' : 'Submit Answer'}
                              </Button>
                            </div>
                          </div>
                        )}

                        {st.verification_type === 'text_answer' && (
                          <div className="flex flex-col sm:flex-row gap-2">
                            <input
                              type="text"
                              value={answers[st.id] || ''}
                              onChange={(e) => setAnswers((prev) => ({ ...prev, [st.id]: e.target.value }))}
                              placeholder="Enter clue answer..."
                              className="flex-1 min-h-[40px] rounded-xl bg-[#0b162c] border border-sky-300/25 px-3 text-sm text-white"
                            />
                            <Button type="button" size="sm" disabled={busy} onClick={() => handleChallengeSubmit(st)}>
                              {busy ? 'Verifying...' : 'Submit Answer'}
                            </Button>
                          </div>
                        )}

                        {st.verification_type === 'qr' && (
                          <div className="flex flex-col sm:flex-row gap-2">
                            <div className="relative flex-1">
                              <QrCode className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                              <input
                                type="text"
                                value={answers[st.id] || ''}
                                onChange={(e) => setAnswers((prev) => ({ ...prev, [st.id]: e.target.value }))}
                                placeholder="Enter QR checkpoint code..."
                                className="w-full min-h-[40px] rounded-xl bg-[#0b162c] border border-sky-300/25 pl-9 pr-3 text-sm font-mono text-white"
                              />
                            </div>
                            <Button type="button" size="sm" disabled={busy} onClick={() => handleChallengeSubmit(st)}>
                              {busy ? 'Checking...' : 'Validate QR'}
                            </Button>
                          </div>
                        )}

                        {st.verification_type === 'image_evidence' && (
                          <div className="flex flex-col gap-2.5">
                            <label className="inline-flex items-center gap-2 text-xs text-cyan-200 cursor-pointer">
                              <Camera className="w-4 h-4" />
                              <span>Select JPEG / PNG / WebP image (max 1 MB)</span>
                              <input
                                type="file"
                                accept="image/jpeg,image/png,image/webp"
                                className="hidden"
                                onChange={(e) => handleFileChange(st.id, e.target.files?.[0] || null)}
                              />
                            </label>
                            {imageData[st.id] && (
                              <img
                                src={imageData[st.id]}
                                alt="Evidence preview"
                                className="w-full max-h-40 object-cover rounded-xl border border-sky-300/25"
                              />
                            )}
                            <input
                              type="text"
                              value={captions[st.id] || ''}
                              onChange={(e) => setCaptions((prev) => ({ ...prev, [st.id]: e.target.value }))}
                              placeholder="Short safe description (optional)"
                              className="min-h-[40px] rounded-xl bg-[#0b162c] border border-sky-300/25 px-3 text-xs text-white"
                            />
                            <div>
                              <Button
                                type="button"
                                size="sm"
                                disabled={busy || !imageData[st.id]}
                                onClick={() => handleChallengeSubmit(st)}
                              >
                                {busy ? 'Uploading...' : 'Submit for Moderation'}
                              </Button>
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            <div className="flex justify-end pt-1">
              <Button type="button" variant="secondary" onClick={onClose}>
                Close Runner
              </Button>
            </div>
          </>
        )}
      </div>
    </Modal>
  );
}
