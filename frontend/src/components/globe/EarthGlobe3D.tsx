import React, { useEffect, useRef, useState } from 'react';
import { Pause, Play, Crosshair } from 'lucide-react';

interface GlobeHub {
  name: string;
  country: string;
  lat: number;
  lng: number;
  isPilot?: boolean;
}

const HUBS: GlobeHub[] = [
  { name: 'Mumbai', country: 'India — Pilot Arena', lat: 19.076, lng: 72.8777, isPilot: true },
  { name: 'New Delhi', country: 'India', lat: 28.6139, lng: 77.209 },
  { name: 'Bengaluru', country: 'India', lat: 12.9716, lng: 77.5946 },
  { name: 'Dubai', country: 'UAE', lat: 25.2048, lng: 55.2708 },
  { name: 'Singapore', country: 'Singapore', lat: 1.3521, lng: 103.8198 },
  { name: 'Tokyo', country: 'Japan', lat: 35.6762, lng: 139.6503 },
  { name: 'London', country: 'UK', lat: 51.5072, lng: -0.1276 },
  { name: 'Paris', country: 'France', lat: 48.8566, lng: 2.3522 },
  { name: 'New York', country: 'USA', lat: 40.7128, lng: -74.006 },
  { name: 'Sydney', country: 'Australia', lat: -33.8688, lng: 151.2093 },
  { name: 'Cape Town', country: 'South Africa', lat: -33.9249, lng: 18.4241 },
  { name: 'São Paulo', country: 'Brazil', lat: -23.5505, lng: -46.6333 },
];

// Lightweight simplified continental outlines [lat, lng] for zero-bandwidth fast rendering
const CONTINENTS: Array<Array<[number, number]>> = [
  // North America
  [[70,-160],[68,-135],[60,-110],[50,-65],[42,-70],[30,-82],[25,-80],[20,-97],[10,-84],[18,-105],[32,-117],[48,-125],[60,-148]],
  // South America
  [[10,-75],[6,-55],[-5,-35],[-23,-43],[-40,-63],[-54,-68],[-42,-74],[-18,-71],[-5,-81]],
  // Europe
  [[70,25],[60,30],[50,35],[42,26],[38,14],[41,-8],[51,-5],[58,6],[66,14]],
  // Africa
  [[35,-6],[36,10],[31,32],[12,44],[-2,41],[-26,33],[-34,19],[-15,12],[5,2],[14,-17],[28,-13]],
  // Asia + India
  [[70,40],[72,95],[68,145],[55,160],[40,140],[31,122],[21,108],[10,103],[1,104],[12,99],[22,91],[16,81],[8,77],[21,69],[25,62],[26,50],[36,36],[48,40]],
  // Australia
  [[-12,131],[-16,145],[-28,153],[-37,145],[-34,116],[-21,114]],
];

function deg2rad(d: number) {
  return (d * Math.PI) / 180;
}

function project(lat: number, lng: number, rotLng: number, rotLat: number, radius: number, cx: number, cy: number) {
  const phi = deg2rad(lat);
  const lam = deg2rad(lng - rotLng);
  const phi0 = deg2rad(rotLat);

  const cosC = Math.sin(phi0) * Math.sin(phi) + Math.cos(phi0) * Math.cos(phi) * Math.cos(lam);
  const x = radius * Math.cos(phi) * Math.sin(lam);
  const y = radius * (Math.cos(phi0) * Math.sin(phi) - Math.sin(phi0) * Math.cos(phi) * Math.cos(lam));
  return { x: cx + x, y: cy - y, visible: cosC >= 0, depth: cosC };
}

export function EarthGlobe3D({
  onSelectMumbai,
  className = '',
}: {
  onSelectMumbai?: () => void;
  className?: string;
}) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const prefersReduced =
    typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  const [paused, setPaused] = useState(prefersReduced);
  const rotRef = useRef({ lng: 72.8, lat: 18 }); // Start centered near Mumbai, India
  const dragRef = useRef<{ active: boolean; x: number; y: number }>({ active: false, x: 0, y: 0 });
  const [hoveredHub, setHoveredHub] = useState<string | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let rafId = 0;

    const render = () => {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const width = Math.max(260, Math.floor(rect.width));
      const height = Math.max(260, Math.floor(rect.height));

      if (canvas.width !== width * dpr || canvas.height !== height * dpr) {
        canvas.width = width * dpr;
        canvas.height = height * dpr;
      }

      ctx.save();
      ctx.scale(dpr, dpr);
      ctx.clearRect(0, 0, width, height);

      const cx = width / 2;
      const cy = height / 2;
      const radius = Math.min(width, height) * 0.37;

      // Ambient outer atmospheric halo
      const halo = ctx.createRadialGradient(cx, cy, radius * 0.85, cx, cy, radius * 1.28);
      halo.addColorStop(0, 'rgba(0, 229, 255, 0.24)');
      halo.addColorStop(0.45, 'rgba(56, 189, 248, 0.08)');
      halo.addColorStop(1, 'rgba(3, 7, 18, 0)');
      ctx.fillStyle = halo;
      ctx.beginPath();
      ctx.arc(cx, cy, radius * 1.28, 0, Math.PI * 2);
      ctx.fill();

      // Subtle orbital ring
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(-0.26);
      ctx.strokeStyle = 'rgba(125, 211, 252, 0.25)';
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.ellipse(0, 0, radius * 1.22, radius * 0.36, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();

      // Globe body sphere gradient
      const sphere = ctx.createRadialGradient(cx - radius * 0.32, cy - radius * 0.3, radius * 0.1, cx, cy, radius);
      sphere.addColorStop(0, '#0f2a52');
      sphere.addColorStop(0.55, '#07142b');
      sphere.addColorStop(1, '#020612');
      ctx.fillStyle = sphere;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.fill();

      // Clip interior features to sphere
      ctx.save();
      ctx.beginPath();
      ctx.arc(cx, cy, radius - 0.5, 0, Math.PI * 2);
      ctx.clip();

      const { lng: rotLng, lat: rotLat } = rotRef.current;

      // Latitude / Longitude graticule
      ctx.strokeStyle = 'rgba(125, 211, 252, 0.1)';
      ctx.lineWidth = 0.8;
      for (let lat = -60; lat <= 60; lat += 30) {
        ctx.beginPath();
        let started = false;
        for (let lng = -180; lng <= 180; lng += 6) {
          const p = project(lat, lng, rotLng, rotLat, radius, cx, cy);
          if (p.visible) {
            if (!started) {
              ctx.moveTo(p.x, p.y);
              started = true;
            } else {
              ctx.lineTo(p.x, p.y);
            }
          } else {
            started = false;
          }
        }
        ctx.stroke();
      }
      for (let lng = -180; lng < 180; lng += 30) {
        ctx.beginPath();
        let started = false;
        for (let lat = -84; lat <= 84; lat += 6) {
          const p = project(lat, lng, rotLng, rotLat, radius, cx, cy);
          if (p.visible) {
            if (!started) {
              ctx.moveTo(p.x, p.y);
              started = true;
            } else {
              ctx.lineTo(p.x, p.y);
            }
          } else {
            started = false;
          }
        }
        ctx.stroke();
      }

      // Continents
      for (const poly of CONTINENTS) {
        ctx.beginPath();
        let anyVisible = false;
        let started = false;
        for (const [lat, lng] of poly) {
          const p = project(lat, lng, rotLng, rotLat, radius, cx, cy);
          if (p.visible) {
            anyVisible = true;
            if (!started) {
              ctx.moveTo(p.x, p.y);
              started = true;
            } else {
              ctx.lineTo(p.x, p.y);
            }
          }
        }
        if (anyVisible) {
          ctx.closePath();
          ctx.fillStyle = 'rgba(0, 180, 216, 0.2)';
          ctx.fill();
          ctx.strokeStyle = 'rgba(125, 211, 252, 0.52)';
          ctx.lineWidth = 1.1;
          ctx.stroke();
        }
      }

      // Arcs connecting global hubs to Mumbai pilot
      const mumbai = HUBS[0];
      const pm = project(mumbai.lat, mumbai.lng, rotLng, rotLat, radius, cx, cy);
      if (pm.visible) {
        for (const hub of HUBS.slice(1, 7)) {
          const ph = project(hub.lat, hub.lng, rotLng, rotLat, radius, cx, cy);
          if (ph.visible) {
            ctx.strokeStyle = 'rgba(0, 229, 255, 0.22)';
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(pm.x, pm.y);
            const mx = (pm.x + ph.x) / 2;
            const my = (pm.y + ph.y) / 2 - 22;
            ctx.quadraticCurveTo(mx, my, ph.x, ph.y);
            ctx.stroke();
          }
        }
      }

      // City hub beacons
      for (const hub of HUBS) {
        const p = project(hub.lat, hub.lng, rotLng, rotLat, radius, cx, cy);
        if (!p.visible) continue;
        if (hub.isPilot) {
          ctx.fillStyle = 'rgba(245, 197, 66, 0.28)';
          ctx.beginPath();
          ctx.arc(p.x, p.y, 11, 0, Math.PI * 2);
          ctx.fill();
          ctx.fillStyle = '#f5c542';
          ctx.beginPath();
          ctx.arc(p.x, p.y, 4.5, 0, Math.PI * 2);
          ctx.fill();
          ctx.font = '600 11px "Space Grotesk", sans-serif';
          ctx.fillStyle = '#fde68a';
          ctx.fillText('MUMBAI PILOT', p.x + 10, p.y + 4);
        } else {
          ctx.fillStyle = '#00e5ff';
          ctx.beginPath();
          ctx.arc(p.x, p.y, 2.6, 0, Math.PI * 2);
          ctx.fill();
          if (p.depth > 0.6) {
            ctx.font = '500 10px Inter, sans-serif';
            ctx.fillStyle = 'rgba(226, 232, 240, 0.78)';
            ctx.fillText(hub.name, p.x + 6, p.y + 3);
          }
        }
      }

      ctx.restore(); // end clip

      // Crisp Fresnel rim highlight
      ctx.strokeStyle = 'rgba(125, 211, 252, 0.42)';
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.stroke();

      ctx.restore();

      if (!paused && !dragRef.current.active) {
        rotRef.current.lng += 0.14;
      }
      rafId = window.requestAnimationFrame(render);
    };

    rafId = window.requestAnimationFrame(render);
    return () => window.cancelAnimationFrame(rafId);
  }, [paused]);

  return (
    <div className={`relative w-full h-full flex flex-col items-center justify-center ${className}`}>
      <canvas
        ref={canvasRef}
        aria-label="Interactive 3D Earth globe centered on the Mumbai pilot region. Drag to rotate."
        className="w-full h-full min-h-0 flex-1 cursor-grab active:cursor-grabbing touch-none"
        onPointerDown={(e) => {
          dragRef.current = { active: true, x: e.clientX, y: e.clientY };
          (e.target as HTMLElement).setPointerCapture?.(e.pointerId);
        }}
        onPointerMove={(e) => {
          if (!dragRef.current.active) return;
          const dx = e.clientX - dragRef.current.x;
          const dy = e.clientY - dragRef.current.y;
          dragRef.current = { active: true, x: e.clientX, y: e.clientY };
          rotRef.current.lng -= dx * 0.35;
          rotRef.current.lat = Math.max(-60, Math.min(60, rotRef.current.lat + dy * 0.25));
        }}
        onPointerUp={() => {
          dragRef.current.active = false;
        }}
      />

      <div className="absolute bottom-3 left-3 right-3 flex flex-wrap items-center justify-between gap-2 pointer-events-none">
        <div className="pointer-events-auto flex items-center gap-2">
          <button
            type="button"
            onClick={() => setPaused((p) => !p)}
            aria-label={paused ? 'Play globe rotation' : 'Pause globe rotation'}
            className="eb-panel rounded-lg px-3 py-1.5 text-xs font-medium text-slate-100 hover:border-cyan-300/60 inline-flex items-center gap-1.5"
          >
            {paused ? <Play className="w-3.5 h-3.5 text-cyan-300" /> : <Pause className="w-3.5 h-3.5 text-cyan-300" />}
            {paused ? 'Play' : 'Pause'}
          </button>
          <button
            type="button"
            onClick={() => {
              rotRef.current = { lng: 72.8, lat: 18 };
              setHoveredHub('Mumbai Pilot');
              onSelectMumbai?.();
            }}
            className="eb-panel rounded-lg px-3 py-1.5 text-xs font-medium text-amber-200 border-amber-300/40 hover:border-amber-300/80 inline-flex items-center gap-1.5"
          >
            <Crosshair className="w-3.5 h-3.5" />
            Focus Mumbai Pilot
          </button>
        </div>
        <span className="eb-panel rounded-lg px-2.5 py-1 text-[11px] font-mono text-slate-300">
          {hoveredHub ? `Locked: ${hoveredHub}` : 'Drag to rotate · Lightweight 3D Canvas'}
        </span>
      </div>
    </div>
  );
}
