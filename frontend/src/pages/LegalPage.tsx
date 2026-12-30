import React, { useState } from 'react';
import { ArrowLeft, CheckCircle2, ShieldCheck, Trash2 } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { useToast } from '../contexts/ToastContext';
import { api } from '../services/api';
import { Button, ErrorBanner } from '../components/ui/Primitives';

type LegalView = 'privacy' | 'delete-account';

interface LegalPageProps {
  view: LegalView;
  onNavigatePath: (path: '/' | '/privacy' | '/delete-account', openAuth?: boolean) => void;
}

export function LegalPage({ view, onNavigatePath }: LegalPageProps) {
  const { user, logout } = useAuth();
  const toast = useToast();

  const [confirmText, setConfirmText] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [deletedMessage, setDeletedMessage] = useState<string | null>(null);

  const handleDelete = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (confirmText.trim().toUpperCase() !== 'DELETE') {
      setError('Please type DELETE in capital letters to confirm permanent account deletion.');
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.deleteAccount(confirmText.trim(), password || undefined);
      setDeletedMessage(res.message);
      setConfirmText('');
      setPassword('');
      await logout();
      toast.push('Account permanently deleted.', 'success');
    } catch (err: any) {
      setError(err?.message || 'Unable to delete account right now. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-[100dvh] bg-[#030712] text-slate-200 flex flex-col">
      <header className="sticky top-0 z-20 border-b border-sky-300/15 bg-[#050b18]/90 backdrop-blur-md">
        <div className="max-w-4xl mx-auto px-3.5 sm:px-6 h-14 sm:h-16 flex items-center justify-between gap-2 sm:gap-4">
          <button
            type="button"
            onClick={() => onNavigatePath('/')}
            className="flex items-center gap-2 text-left group shrink-0 min-w-0"
          >
            <img
              src="/icons/icon-192.png"
              alt="EARTHBOUND"
              className="w-7 h-7 sm:w-8 sm:h-8 rounded-lg border border-cyan-300/40 shrink-0"
            />
            <span className="font-display font-bold tracking-[0.08em] sm:tracking-[0.18em] text-xs sm:text-sm text-white group-hover:text-cyan-200 transition-colors whitespace-nowrap">
              EARTHBOUND
            </span>
          </button>

          <nav aria-label="Legal navigation" className="flex items-center gap-1.5 sm:gap-2 text-[11px] sm:text-xs shrink-0">
            <button
              type="button"
              onClick={() => onNavigatePath('/privacy')}
              className={`px-2.5 sm:px-3 py-1.5 rounded-lg border transition-colors whitespace-nowrap ${
                view === 'privacy'
                  ? 'border-cyan-300/60 bg-cyan-400/15 text-cyan-100'
                  : 'border-sky-300/15 text-slate-300 hover:text-white'
              }`}
            >
              Privacy
            </button>
            <button
              type="button"
              onClick={() => onNavigatePath('/delete-account')}
              className={`px-2.5 sm:px-3 py-1.5 rounded-lg border transition-colors whitespace-nowrap ${
                view === 'delete-account'
                  ? 'border-rose-300/60 bg-rose-500/15 text-rose-100'
                  : 'border-sky-300/15 text-slate-300 hover:text-white'
              }`}
            >
              Delete Account
            </button>
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-4xl w-full mx-auto px-4 sm:px-6 py-8 sm:py-12">
        <button
          type="button"
          onClick={() => onNavigatePath('/')}
          className="inline-flex items-center gap-1.5 text-xs text-cyan-300 hover:underline mb-6"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> Back to EARTHBOUND
        </button>

        {view === 'privacy' ? (
          <article className="eb-panel rounded-2xl p-6 sm:p-10 space-y-6">
            <div className="space-y-2 border-b border-sky-300/15 pb-5">
              <div className="inline-flex items-center gap-2 text-[11px] font-mono uppercase tracking-[0.16em] text-cyan-300">
                <ShieldCheck className="w-4 h-4" /> Privacy &amp; Safety Notice
              </div>
              <h1 className="font-display text-2xl sm:text-3xl font-bold text-white">
                EARTHBOUND Privacy Policy
              </h1>
              <p className="text-xs text-amber-200/90 bg-amber-950/30 border border-amber-300/25 rounded-lg px-3 py-2">
                <strong>Draft Notice:</strong> This policy reflects the current platform architecture
                and India DPDP Act principles. Replace contact placeholders and complete legal
                review before opening public sign-ups.
              </p>
            </div>

            <section className="space-y-2 text-sm leading-relaxed text-slate-300">
              <h2 className="font-display text-lg font-semibold text-white">1. Data We Collect (Minimal Data Principle)</h2>
              <ul className="list-disc pl-5 space-y-1.5">
                <li><strong className="text-slate-100">Account data:</strong> Email address, username, scrypt password hash (never plaintext), preferred language, city, optional interests, and avatar key.</li>
                <li><strong className="text-slate-100">Gameplay data:</strong> Accepted and completed missions, XP ledger, achievements, digital collectibles, teams, and event RSVPs.</li>
                <li><strong className="text-slate-100">Approximate location (opt-in only):</strong> Stored coordinates are rounded to a coarse ~440m grid strictly to display nearby mission distances and opt-in Nearby leaderboards.</li>
                <li><strong className="text-slate-100">Evidence submissions (optional):</strong> Photos uploaded for moderated challenges are SHA-256 hashed to detect duplicate abuse.</li>
              </ul>
            </section>

            <section className="space-y-2 text-sm leading-relaxed text-slate-300">
              <h2 className="font-display text-lg font-semibold text-white">2. What We Do NOT Do</h2>
              <ul className="list-disc pl-5 space-y-1.5">
                <li>We do <strong className="text-slate-100">not</strong> continuously track players in the background.</li>
                <li>We do <strong className="text-slate-100">not</strong> expose any player&apos;s exact live GPS location to other players.</li>
                <li>We do <strong className="text-slate-100">not</strong> sell individual player location histories to advertisers or third parties.</li>
                <li>We do <strong className="text-slate-100">not</strong> store raw payment card details.</li>
              </ul>
            </section>

            <section className="space-y-2 text-sm leading-relaxed text-slate-300">
              <h2 className="font-display text-lg font-semibold text-white">3. Advertiser &amp; Agency Reporting</h2>
              <p>
                All commercial campaign metrics are aggregated and anonymized (impressions, mission
                starts, verified completions, and QR scans). Advertisers and agencies never receive
                individual player identities or location traces. Paid placements are clearly
                labelled <code className="font-mono text-amber-200">SPONSORED</code>.
              </p>
            </section>

            <section className="space-y-2 text-sm leading-relaxed text-slate-300">
              <h2 className="font-display text-lg font-semibold text-white">4. User Rights &amp; Account Deletion</h2>
              <ul className="list-disc pl-5 space-y-1.5">
                <li>Switch profile visibility (<code className="font-mono text-cyan-200">public</code> / <code className="font-mono text-cyan-200">team_only</code> / <code className="font-mono text-cyan-200">private</code>) anytime in <strong>Profile</strong>.</li>
                <li>Disable approximate location storage anytime (clears stored coordinates immediately).</li>
                <li>Control notification preferences, block users, and submit safety or moderation reports directly in the app.</li>
                <li>
                  Permanently delete your account anytime on the{' '}
                  <button
                    type="button"
                    onClick={() => onNavigatePath('/delete-account')}
                    className="text-cyan-300 hover:underline font-medium"
                  >
                    Account Deletion page
                  </button>{' '}
                  or via <strong>Profile → Delete Account</strong>.
                </li>
              </ul>
            </section>

            <section className="space-y-2 text-sm leading-relaxed text-slate-300">
              <h2 className="font-display text-lg font-semibold text-white">5. Android App Permissions</h2>
              <ul className="list-disc pl-5 space-y-1.5">
                <li><code className="font-mono text-cyan-200">INTERNET</code>: Connects to the EARTHBOUND API and map tiles.</li>
                <li><code className="font-mono text-cyan-200">ACCESS_COARSE_LOCATION</code> / <code className="font-mono text-cyan-200">ACCESS_FINE_LOCATION</code> (foreground only): Used solely while the app is open when you check nearby missions or validate mission proximity. <strong className="text-slate-100">Background location is not requested.</strong></li>
              </ul>
            </section>

            <section className="space-y-2 text-sm leading-relaxed text-slate-300">
              <h2 className="font-display text-lg font-semibold text-white">6. Children&apos;s Privacy &amp; Real-World Safety</h2>
              <p>
                Age-gating and parental consent rules under India&apos;s DPDP framework must be
                verified prior to public launch. Missions are restricted to approved public spaces;
                never trespass, enter active roads or railway tracks, or stare at your screen while
                walking or crossing roads.
              </p>
            </section>

            <section className="space-y-1.5 text-sm leading-relaxed text-slate-300 border-t border-sky-300/15 pt-5">
              <h2 className="font-display text-lg font-semibold text-white">7. Grievance Officer &amp; Contact</h2>
              <p>Operator: <span className="text-slate-300">{import.meta.env.VITE_LEGAL_ENTITY_NAME || 'Yogesh Jankar'}</span></p>
              <p>Grievance Officer (India DPDP Act): <span className="text-slate-300">{import.meta.env.VITE_GRIEVANCE_OFFICER || 'Yogesh Jankar, Founder & Grievance Officer'}</span></p>
              <p>Privacy &amp; Deletion Requests: <code className="font-mono text-cyan-200">{import.meta.env.VITE_PRIVACY_EMAIL || 'yogeshjankar17@gmail.com'}</code></p>
              <p>Location: <span className="text-slate-300">{import.meta.env.VITE_LEGAL_ADDRESS || 'Mumbai, Maharashtra, India 401107'}</span></p>
            </section>
          </article>
        ) : (
          <article className="eb-panel rounded-2xl p-6 sm:p-10 space-y-6">
            <div className="space-y-2 border-b border-sky-300/15 pb-5">
              <div className="inline-flex items-center gap-2 text-[11px] font-mono uppercase tracking-[0.16em] text-rose-300">
                <Trash2 className="w-4 h-4" /> Account &amp; Data Deletion
              </div>
              <h1 className="font-display text-2xl sm:text-3xl font-bold text-white">
                Delete Your EARTHBOUND Account
              </h1>
              <p className="text-sm text-slate-300 leading-relaxed">
                You can permanently delete your EARTHBOUND account and associated personal data
                directly from this page or inside the app under <strong>Profile → Delete Account</strong>.
              </p>
            </div>

            <section className="grid sm:grid-cols-2 gap-4 text-sm">
              <div className="rounded-xl border border-rose-300/20 bg-rose-950/15 p-4 space-y-2">
                <h2 className="font-semibold text-rose-200">What is permanently deleted</h2>
                <ul className="list-disc pl-5 space-y-1 text-slate-300 text-xs leading-relaxed">
                  <li>Account credentials, email, username, and profile settings</li>
                  <li>Stored approximate location coordinates and preferences</li>
                  <li>Active sessions, tokens, and personal notification history</li>
                  <li>Team memberships and personal gameplay profile data</li>
                </ul>
              </div>
              <div className="rounded-xl border border-sky-300/20 bg-[#050b18]/70 p-4 space-y-2">
                <h2 className="font-semibold text-cyan-200">What may be retained (non-identifying)</h2>
                <ul className="list-disc pl-5 space-y-1 text-slate-300 text-xs leading-relaxed">
                  <li>Aggregated, anonymous campaign totals (no user identity)</li>
                  <li>Minimal security audit event recording that deletion was requested</li>
                  <li>Mandatory tax/invoice records for business advertisers where required by law</li>
                </ul>
              </div>
            </section>

            {deletedMessage ? (
              <div className="rounded-xl border border-emerald-300/35 bg-emerald-950/25 p-5 flex items-start gap-3">
                <CheckCircle2 className="w-5 h-5 text-emerald-300 shrink-0 mt-0.5" />
                <div className="space-y-1 text-sm">
                  <p className="font-semibold text-emerald-100">{deletedMessage}</p>
                  <p className="text-xs text-slate-300">
                    Your session has been signed out. You can close this page or return home.
                  </p>
                </div>
              </div>
            ) : user ? (
              <form onSubmit={handleDelete} className="rounded-xl border border-rose-400/30 bg-rose-950/20 p-5 space-y-4">
                <div className="space-y-1">
                  <h2 className="font-display text-base font-semibold text-white">
                    Signed in as <span className="text-cyan-200">{user.email}</span>
                  </h2>
                  <p className="text-xs text-slate-300">
                    This action is immediate and cannot be undone. Type <code className="font-mono text-rose-200">DELETE</code> below to confirm.
                  </p>
                </div>

                {error && <ErrorBanner message={error} />}

                <div className="grid sm:grid-cols-2 gap-4">
                  <div className="flex flex-col gap-1.5">
                    <label htmlFor="delete-confirm-text" className="text-xs font-medium text-slate-200">
                      Confirmation word
                    </label>
                    <input
                      id="delete-confirm-text"
                      type="text"
                      required
                      placeholder="Type DELETE"
                      value={confirmText}
                      onChange={(e) => setConfirmText(e.target.value)}
                      className="w-full min-h-[44px] rounded-xl bg-[#050b18] border border-rose-300/30 px-3.5 text-white font-mono text-sm"
                    />
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <label htmlFor="delete-password" className="text-xs font-medium text-slate-200">
                      Password <span className="text-slate-400">(optional extra check)</span>
                    </label>
                    <input
                      id="delete-password"
                      type="password"
                      autoComplete="current-password"
                      placeholder="••••••••"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      className="w-full min-h-[44px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3.5 text-white text-sm"
                    />
                  </div>
                </div>

                <Button type="submit" variant="danger" disabled={submitting}>
                  {submitting ? 'Deleting account...' : 'Permanently delete my account'}
                </Button>
              </form>
            ) : (
              <div className="rounded-xl border border-sky-300/20 bg-[#050b18]/80 p-5 space-y-3">
                <h2 className="font-display text-base font-semibold text-white">
                  How to delete your account
                </h2>
                <ol className="list-decimal pl-5 space-y-1.5 text-sm text-slate-300">
                  <li>Sign in to your EARTHBOUND account.</li>
                  <li>Return to this page or open <strong>Profile → Delete Account</strong>.</li>
                  <li>Type <code className="font-mono text-rose-200">DELETE</code> and confirm—deletion is immediate.</li>
                </ol>
                <div className="pt-2 flex flex-wrap items-center gap-3">
                  <Button type="button" onClick={() => onNavigatePath('/', true)}>
                    Sign in to delete account
                  </Button>
                  <span className="text-xs text-slate-400">
                    Can&apos;t sign in? Email <code className="font-mono text-cyan-200">{import.meta.env.VITE_PRIVACY_EMAIL || 'yogeshjankar17@gmail.com'}</code> from your registered email address.
                  </span>
                </div>
              </div>
            )}
          </article>
        )}
      </main>
    </div>
  );
}
