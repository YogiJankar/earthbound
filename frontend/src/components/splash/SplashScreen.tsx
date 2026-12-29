import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { ArrowRight } from 'lucide-react';
import { Button } from '../ui/Primitives';

export function SplashScreen({ onEnter }: { onEnter: () => void }) {
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    const start = window.setInterval(() => {
      setProgress((prev) => {
        if (prev >= 100) {
          window.clearInterval(start);
          return 100;
        }
        return prev + 25;
      });
    }, 240);
    return () => window.clearInterval(start);
  }, []);

  return (
    <div className="relative min-h-[100dvh] w-full overflow-hidden bg-[#030712] flex flex-col justify-between">
      {/* Cinematic generated Earth horizon image */}
      <img
        src="/assets/earthbound-hero.jpg"
        alt="Orbital night view of Earth highlighting India and Eurasia"
        className="absolute inset-0 w-full h-full object-cover object-center opacity-90 select-none pointer-events-none"
      />
      <div
        className="absolute inset-0 pointer-events-none"
        style={{
          background:
            'linear-gradient(95deg, rgba(3,7,18,0.92) 0%, rgba(3,7,18,0.68) 48%, rgba(3,7,18,0.22) 100%)',
        }}
      />

      {/* Top Brand Bar */}
      <header className="relative z-10 flex items-center justify-between px-6 sm:px-12 pt-6 sm:pt-8">
        <div className="flex items-center gap-3">
          <img
            src="/assets/earthbound-emblem.jpg"
            alt="EARTHBOUND emblem"
            className="w-10 h-10 rounded-xl border border-cyan-300/40 object-cover"
          />
          <span className="font-display font-bold tracking-[0.22em] text-sm sm:text-base text-white">
            EARTHBOUND
          </span>
        </div>
        <span className="font-mono text-[11px] uppercase tracking-[0.18em] text-cyan-200/90 border border-cyan-300/30 bg-[#050b18]/60 rounded-full px-3 py-1">
          Phase 6 · Mumbai Pilot Build
        </span>
      </header>

      {/* Center / Left Hero Content */}
      <main className="relative z-10 px-6 sm:px-12 py-12 max-w-2xl">
        <motion.div
          initial={{ opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }}
        >
          <h1 className="font-display text-5xl sm:text-7xl font-bold tracking-[-0.03em] text-white leading-[0.98]">
            EARTHBOUND
          </h1>
          <p className="mt-4 font-display text-lg sm:text-2xl tracking-[0.14em] uppercase text-cyan-200">
            The World Is Your Playground.
          </p>
          <p className="mt-5 text-base sm:text-lg text-slate-200/90 max-w-xl leading-relaxed">
            A free-to-play, real-world multiplayer exploration, discovery, and commercial gaming platform.
            Turn parks, historic districts, and entire cities into safe, interactive playgrounds.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Button type="button" size="lg" onClick={onEnter} id="btn-enter-earthbound">
              Enter Platform
              <ArrowRight className="w-5 h-5" />
            </Button>
            <div className="text-xs font-mono text-slate-300 flex items-center gap-2">
              <span className="inline-block w-24 h-1.5 rounded-full bg-white/15 overflow-hidden">
                <span
                  className="block h-full bg-[#00e5ff] transition-all duration-300"
                  style={{ width: `${progress}%` }}
                />
              </span>
              <span>{progress < 100 ? 'Syncing orbital grid...' : 'Systems ready'}</span>
            </div>
          </div>
        </motion.div>
      </main>

      {/* Footer trust strip */}
      <footer className="relative z-10 px-6 sm:px-12 pb-6 sm:pb-8 flex flex-wrap items-center justify-between gap-4 text-xs text-slate-300/90">
        <div className="flex flex-wrap gap-x-6 gap-y-2">
          <span>Free for players</span>
          <span>Privacy-first location</span>
          <span>Safety-governed public zones</span>
          <span>Advertiser & Agency ecosystem</span>
        </div>
        <span className="font-mono text-slate-400">Pilot region: Mumbai, India</span>
      </footer>
    </div>
  );
}
