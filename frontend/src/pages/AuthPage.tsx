import React, { useState } from 'react';
import { Eye, EyeOff, KeyRound, ShieldCheck } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { useToast } from '../contexts/ToastContext';
import { api } from '../services/api';
import { AVATAR_OPTIONS, Button, ErrorBanner } from '../components/ui/Primitives';

const INTEREST_OPTIONS = [
  'Heritage',
  'Architecture',
  'Photography',
  'Geography',
  'Walking Trails',
  'Treasure Hunts',
  'Puzzles',
  'Team Challenges',
];

type Mode = 'login' | 'register' | 'forgot' | 'reset';

export function AuthPage({
  onBackToSplash,
  onOpenLegal,
}: {
  onBackToSplash: () => void;
  onOpenLegal?: (path: '/privacy' | '/delete-account') => void;
}) {
  const { login, register } = useAuth();
  const toast = useToast();

  const [mode, setMode] = useState<Mode>('login');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);

  // Fields
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [username, setUsername] = useState('');
  const [avatarKey, setAvatarKey] = useState('compass');
  const [language, setLanguage] = useState('en');
  const [cityName, setCityName] = useState('Mumbai');
  const [interests, setInterests] = useState<string[]>(['Heritage', 'Geography']);
  const [privacyConsent, setPrivacyConsent] = useState(false);
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');

  const toggleInterest = (tag: string) => {
    setInterests((prev) => (prev.includes(tag) ? prev.filter((x) => x !== tag) : [...prev, tag]));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    setSubmitting(true);

    try {
      if (mode === 'login') {
        await login(email, password);
        toast.push('Welcome back to EARTHBOUND.', 'success');
      } else if (mode === 'register') {
        if (!privacyConsent) {
          setError('Please accept the privacy & safety notice to create your account.');
          setSubmitting(false);
          return;
        }
        await register({
          email,
          password,
          username,
          avatar_key: avatarKey,
          preferred_language: language,
          city_name: cityName,
          interests,
          privacy_consent: privacyConsent,
        });
        toast.push('Explorer account created! Check the banner to verify your email.', 'success');
      } else if (mode === 'forgot') {
        const res = await api.forgotPassword(email);
        setInfo(
          res.dev_reset_token
            ? `${res.message} Dev reset token (no SMTP configured): ${res.dev_reset_token}`
            : res.message
        );
        if (res.dev_reset_token) {
          setResetToken(res.dev_reset_token);
          setMode('reset');
        }
      } else if (mode === 'reset') {
        const res = await api.resetPassword(resetToken, newPassword);
        toast.push(res.message, 'success');
        setMode('login');
        setPassword('');
      }
    } catch (err: any) {
      setError(err?.message || 'Authentication failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-[100dvh] flex flex-col lg:flex-row">
      {/* Left Brand Showcase */}
      <div className="relative lg:w-5/12 min-h-[220px] lg:min-h-[100dvh] overflow-hidden flex flex-col justify-between p-6 sm:p-10 bg-[#050b18]">
        <img
          src="/assets/earthbound-hero.jpg"
          alt="Planet Earth glowing from orbit"
          className="absolute inset-0 w-full h-full object-cover opacity-55"
        />
        <div
          className="absolute inset-0"
          style={{
            background: 'linear-gradient(180deg, rgba(3,7,18,0.65) 0%, rgba(3,7,18,0.92) 100%)',
          }}
        />
        <div className="relative z-10 flex items-center justify-between">
          <button type="button" onClick={onBackToSplash} className="flex items-center gap-2.5">
            <img
              src="/assets/earthbound-emblem.jpg"
              alt="EARTHBOUND"
              className="w-9 h-9 rounded-lg border border-cyan-300/40"
            />
            <span className="font-display font-bold tracking-[0.2em] text-sm text-white">EARTHBOUND</span>
          </button>
        </div>

        <div className="relative z-10 mt-8 lg:mt-0">
          <h1 className="font-display text-3xl sm:text-4xl font-bold text-white tracking-tight leading-tight">
            Your city is about to become a live playground.
          </h1>
          <p className="mt-3 text-sm text-slate-300 leading-relaxed max-w-md">
            Free to play. Privacy-first approximate location. We never track you in the background or sell
            individual location histories.
          </p>
          <div className="mt-5 flex items-center gap-2 text-xs text-cyan-200">
            <ShieldCheck className="w-4 h-4 shrink-0" />
            <span>Minimal data collection · DPDP-aligned controls · Delete anytime</span>
          </div>
        </div>
      </div>

      {/* Right Auth Form */}
      <div className="flex-1 flex items-center justify-center p-5 sm:p-10">
        <div className="w-full max-w-lg eb-panel rounded-2xl p-6 sm:p-8">
          {/* Mode Switcher */}
          <div className="flex rounded-xl bg-[#050b18] p-1 border border-sky-300/15 mb-6" role="tablist" aria-label="Authentication mode">
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'login'}
              onClick={() => { setMode('login'); setError(null); setInfo(null); }}
              className={`flex-1 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                mode === 'login' ? 'bg-cyan-400/20 text-cyan-200' : 'text-slate-300 hover:text-white'
              }`}
            >
              Sign in
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'register'}
              onClick={() => { setMode('register'); setError(null); setInfo(null); }}
              className={`flex-1 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                mode === 'register' ? 'bg-cyan-400/20 text-cyan-200' : 'text-slate-300 hover:text-white'
              }`}
            >
              Create account
            </button>
          </div>

          <h2 className="font-display text-2xl font-bold text-white mb-1">
            {mode === 'login' && 'Sign in to EARTHBOUND'}
            {mode === 'register' && 'Create your explorer profile'}
            {mode === 'forgot' && 'Reset your password'}
            {mode === 'reset' && 'Set a new password'}
          </h2>
          <p className="text-sm text-slate-300 mb-5">
            {mode === 'login' && 'Access Player, Business, or Control experiences with one account.'}
            {mode === 'register' && 'Only essential exploration fields are collected.'}
            {mode === 'forgot' && 'Enter your account email to receive a reset token.'}
            {mode === 'reset' && 'Enter your single-use token and choose a strong new password.'}
          </p>

          {error && <div className="mb-4"><ErrorBanner message={error} /></div>}
          {info && (
            <div role="status" className="mb-4 rounded-xl border border-cyan-300/35 bg-cyan-950/40 px-4 py-3 text-xs text-cyan-100 break-all">
              {info}
            </div>
          )}

          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            {(mode === 'login' || mode === 'register' || mode === 'forgot') && (
              <div className="flex flex-col gap-1.5">
                <label htmlFor="auth-email" className="text-xs font-medium text-slate-200">
                  Email address <span className="text-rose-300" aria-hidden="true">*</span>
                </label>
                <input
                  id="auth-email"
                  name="email"
                  type="email"
                  autoComplete="username"
                  spellCheck={false}
                  autoCapitalize="none"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full min-h-[48px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3.5 text-white focus:border-cyan-300 focus:outline-none"
                  placeholder="you@example.com"
                />
              </div>
            )}

            {(mode === 'login' || mode === 'register') && (
              <div className="flex flex-col gap-1.5">
                <div className="flex items-center justify-between">
                  <label htmlFor="auth-password" className="text-xs font-medium text-slate-200">
                    Password <span className="text-rose-300" aria-hidden="true">*</span>
                  </label>
                  <button
                    type="button"
                    aria-pressed={showPassword}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    onClick={() => setShowPassword((s) => !s)}
                    className="text-xs text-cyan-300 hover:underline inline-flex items-center gap-1"
                  >
                    {showPassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                    {showPassword ? 'Hide' : 'Show'}
                  </button>
                </div>
                <input
                  id="auth-password"
                  name="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
                  minLength={mode === 'register' ? 8 : 1}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  aria-describedby={mode === 'register' ? 'pw-hint' : undefined}
                  className="w-full min-h-[48px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3.5 text-white focus:border-cyan-300 focus:outline-none"
                  placeholder={mode === 'register' ? 'Minimum 8 characters' : 'Enter password'}
                />
                {mode === 'register' && (
                  <span id="pw-hint" className="text-[11px] text-slate-400">
                    Use 8 or more characters. Password managers and pasting are supported.
                  </span>
                )}
              </div>
            )}

            {mode === 'register' && (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="flex flex-col gap-1.5">
                    <label htmlFor="auth-username" className="text-xs font-medium text-slate-200">
                      Explorer username <span className="text-rose-300" aria-hidden="true">*</span>
                    </label>
                    <input
                      id="auth-username"
                      name="username"
                      type="text"
                      autoComplete="nickname"
                      autoCorrect="off"
                      autoCapitalize="none"
                      spellCheck={false}
                      required
                      minLength={3}
                      maxLength={32}
                      pattern="^[a-zA-Z0-9_.\-]+$"
                      value={username}
                      onChange={(e) => setUsername(e.target.value)}
                      className="w-full min-h-[48px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3.5 text-white focus:border-cyan-300 focus:outline-none"
                      placeholder="mumbai_scout"
                    />
                  </div>
                  <div className="flex flex-col gap-1.5">
                    <label htmlFor="auth-city" className="text-xs font-medium text-slate-200">City</label>
                    <input
                      id="auth-city"
                      name="city"
                      type="text"
                      value={cityName}
                      onChange={(e) => setCityName(e.target.value)}
                      className="w-full min-h-[48px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3.5 text-white focus:border-cyan-300 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="flex flex-col gap-1.5">
                  <label htmlFor="auth-lang" className="text-xs font-medium text-slate-200">Preferred language</label>
                  <select
                    id="auth-lang"
                    value={language}
                    onChange={(e) => setLanguage(e.target.value)}
                    className="w-full min-h-[48px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3.5 text-white focus:border-cyan-300 focus:outline-none"
                  >
                    <option value="en">English</option>
                    <option value="hi">Hindi (हिन्दी)</option>
                    <option value="mr">Marathi (मराठी)</option>
                  </select>
                </div>

                <fieldset className="flex flex-col gap-2">
                  <legend className="text-xs font-medium text-slate-200 mb-1">Choose avatar</legend>
                  <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
                    {AVATAR_OPTIONS.map((av) => (
                      <button
                        key={av.key}
                        type="button"
                        onClick={() => setAvatarKey(av.key)}
                        aria-pressed={avatarKey === av.key}
                        className={`rounded-xl py-2 px-1 border text-center transition-colors ${
                          avatarKey === av.key
                            ? 'bg-cyan-400/20 border-cyan-300 text-white'
                            : 'bg-[#050b18] border-sky-300/20 text-slate-300 hover:border-sky-300/45'
                        }`}
                      >
                        <div className="text-xl">{av.emoji}</div>
                        <div className="text-[10px] mt-0.5 truncate">{av.label}</div>
                      </button>
                    ))}
                  </div>
                </fieldset>

                <fieldset>
                  <legend className="text-xs font-medium text-slate-200 mb-1.5">Optional interests</legend>
                  <div className="flex flex-wrap gap-1.5">
                    {INTEREST_OPTIONS.map((tag) => {
                      const active = interests.includes(tag);
                      return (
                        <button
                          key={tag}
                          type="button"
                          onClick={() => toggleInterest(tag)}
                          aria-pressed={active}
                          className={`rounded-full px-3 py-1 text-xs border transition-colors ${
                            active
                              ? 'bg-cyan-400/20 border-cyan-300/60 text-cyan-100'
                              : 'bg-[#050b18] border-sky-300/20 text-slate-300 hover:text-white'
                          }`}
                        >
                          {tag}
                        </button>
                      );
                    })}
                  </div>
                </fieldset>

                <div className="flex items-start gap-2.5 pt-1">
                  <input
                    id="privacy-consent"
                    type="checkbox"
                    checked={privacyConsent}
                    onChange={(e) => setPrivacyConsent(e.target.checked)}
                    className="mt-1 w-4 h-4 rounded"
                  />
                  <label htmlFor="privacy-consent" className="text-xs text-slate-300 leading-relaxed">
                    I agree to EARTHBOUND's privacy-first location policy (no background tracking, no exact live
                    location sharing) and safe public exploration guidelines.
                  </label>
                </div>
              </>
            )}

            {mode === 'reset' && (
              <>
                <div className="flex flex-col gap-1.5">
                  <label htmlFor="reset-token" className="text-xs font-medium text-slate-200">Reset token</label>
                  <input
                    id="reset-token"
                    type="text"
                    required
                    value={resetToken}
                    onChange={(e) => setResetToken(e.target.value)}
                    className="w-full min-h-[48px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3.5 text-white font-mono text-sm"
                  />
                </div>
                <div className="flex flex-col gap-1.5">
                  <label htmlFor="reset-new-pw" className="text-xs font-medium text-slate-200">New password</label>
                  <input
                    id="reset-new-pw"
                    type="password"
                    autoComplete="new-password"
                    minLength={8}
                    required
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    className="w-full min-h-[48px] rounded-xl bg-[#050b18] border border-sky-300/25 px-3.5 text-white"
                  />
                </div>
              </>
            )}

            <Button type="submit" size="lg" disabled={submitting} className="mt-1 w-full">
              {submitting
                ? 'Processing...'
                : mode === 'login'
                  ? 'Sign in'
                  : mode === 'register'
                    ? 'Create explorer account'
                    : mode === 'forgot'
                      ? 'Send reset token'
                      : 'Update password'}
            </Button>
          </form>

          {mode === 'login' && (
            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs">
              <button
                type="button"
                onClick={() => { setMode('forgot'); setError(null); setInfo(null); }}
                className="text-cyan-300 hover:underline inline-flex items-center gap-1"
              >
                <KeyRound className="w-3.5 h-3.5" /> Forgot password?
              </button>
              <span className="text-slate-400">Google OAuth activates when configured</span>
            </div>
          )}

          {(mode === 'forgot' || mode === 'reset') && (
            <button
              type="button"
              onClick={() => { setMode('login'); setError(null); setInfo(null); }}
              className="mt-4 text-xs text-cyan-300 hover:underline"
            >
              Back to sign in
            </button>
          )}

          {/* Dev Admin quick hint */}
          <div className="mt-6 rounded-xl border border-amber-300/25 bg-amber-950/20 px-3.5 py-2.5 text-[11px] text-amber-100/90">
            <strong>Dev Mode Tip:</strong> Test Control Portal with seeded admin{' '}
            <code className="font-mono text-amber-200">admin@earthbound.dev</code> /{' '}
            <code className="font-mono text-amber-200">EarthboundDev!2026</code> (disabled outside dev env).
          </div>

          {onOpenLegal && (
            <div className="mt-5 flex items-center justify-center gap-4 text-[11px] text-slate-400">
              <button
                type="button"
                onClick={() => onOpenLegal('/privacy')}
                className="hover:text-cyan-200 hover:underline"
              >
                Privacy Policy
              </button>
              <span aria-hidden="true">•</span>
              <button
                type="button"
                onClick={() => onOpenLegal('/delete-account')}
                className="hover:text-cyan-200 hover:underline"
              >
                Delete Account
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
