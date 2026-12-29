import React, { useEffect, useRef } from 'react';
import { X } from 'lucide-react';

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  className = '',
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'gold';
  size?: 'sm' | 'md' | 'lg';
}) {
  const base =
    'inline-flex items-center justify-center gap-2 font-medium rounded-xl transition-colors duration-150 disabled:opacity-50 disabled:cursor-not-allowed min-h-[44px]';
  const sizes = {
    sm: 'px-3 py-1.5 text-xs min-h-[36px]',
    md: 'px-4 py-2.5 text-sm',
    lg: 'px-6 py-3.5 text-base',
  };
  const variants = {
    primary: 'bg-[#00e5ff] text-[#030712] hover:bg-[#5ceeff] font-semibold',
    secondary: 'bg-[#0f2140] text-slate-100 border border-sky-300/30 hover:border-cyan-300/60 hover:bg-[#142c54]',
    ghost: 'bg-transparent text-slate-200 hover:bg-white/5 hover:text-white',
    danger: 'bg-rose-500/20 text-rose-200 border border-rose-400/40 hover:bg-rose-500/30',
    gold: 'bg-[#f5c542] text-[#030712] hover:bg-[#fbd467] font-semibold',
  };
  return (
    <button className={`${base} ${sizes[size]} ${variants[variant]} ${className}`} {...props}>
      {children}
    </button>
  );
}

export function Badge({
  children,
  tone = 'cyan',
  className = '',
}: {
  children: React.ReactNode;
  tone?: 'cyan' | 'gold' | 'emerald' | 'rose' | 'slate' | 'violet';
  className?: string;
}) {
  const tones = {
    cyan: 'bg-cyan-400/15 text-cyan-200 border-cyan-300/35',
    gold: 'bg-amber-400/15 text-amber-200 border-amber-300/40',
    emerald: 'bg-emerald-400/15 text-emerald-200 border-emerald-300/35',
    rose: 'bg-rose-400/15 text-rose-200 border-rose-300/35',
    slate: 'bg-slate-400/15 text-slate-200 border-slate-300/30',
    violet: 'bg-violet-400/15 text-violet-200 border-violet-300/35',
  };
  return (
    <span
      className={`inline-flex items-center gap-1 whitespace-nowrap shrink-0 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide uppercase ${tones[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

/** Native accessible modal <dialog> wrapper following Modern Web Guidance */
export function Modal({
  open,
  onClose,
  titleId,
  title,
  children,
}: {
  open: boolean;
  onClose: () => void;
  titleId: string;
  title: string;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      className="eb-dialog"
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      onClose={() => {
        if (ref.current) ref.current.returnValue = '';
        onClose();
      }}
    >
      <div className="p-5 sm:p-6">
        <div className="flex items-start justify-between gap-4 mb-4">
          <h2 id={titleId} className="font-display text-xl font-bold text-slate-50 tracking-tight">
            {title}
          </h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close dialog"
            className="rounded-lg p-1.5 text-slate-300 hover:bg-white/10 hover:text-white transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="eb-panel rounded-2xl p-8 text-center flex flex-col items-center gap-3">
      <div className="w-12 h-12 rounded-2xl bg-cyan-400/10 border border-cyan-300/25 flex items-center justify-center text-cyan-300">
        {icon}
      </div>
      <h3 className="font-display text-lg font-semibold text-white">{title}</h3>
      <p className="text-sm text-slate-300 max-w-md">{description}</p>
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

export function ErrorBanner({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div
      role="alert"
      className="rounded-xl border border-rose-400/40 bg-rose-950/40 px-4 py-3 text-sm text-rose-100 flex flex-wrap items-center justify-between gap-3"
    >
      <span>{message}</span>
      {onRetry && (
        <Button type="button" variant="danger" size="sm" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
}

export const AVATAR_OPTIONS = [
  { key: 'compass', label: 'Navigator', emoji: '🧭' },
  { key: 'orbit', label: 'Orbiter', emoji: '🛰️' },
  { key: 'atlas', label: 'Cartographer', emoji: '🗺️' },
  { key: 'flare', label: 'Pathfinder', emoji: '✨' },
  { key: 'anchor', label: 'Voyager', emoji: '⚓' },
  { key: 'radar', label: 'Scout', emoji: '📡' },
];

export function getAvatarEmoji(key: string): string {
  return AVATAR_OPTIONS.find((a) => a.key === key)?.emoji || '🧭';
}
