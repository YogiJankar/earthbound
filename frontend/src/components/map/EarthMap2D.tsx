import React, { useEffect, useRef, useState } from 'react';
import maplibregl from 'maplibre-gl';
import { AlertTriangle, MapPin, ShieldAlert } from 'lucide-react';
import type { Mission, WorldLocation } from '../../types';

const MUMBAI_CENTER: [number, number] = [72.8577, 19.046];
const MAP_STYLE =
  import.meta.env.VITE_MAP_STYLE_URL ||
  'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';

export function EarthMap2D({
  missions,
  locations,
  playerApproxCoords,
  selectedMissionId,
  onSelectMission,
}: {
  missions: Mission[];
  locations: WorldLocation[];
  playerApproxCoords: { lat: number; lng: number } | null;
  selectedMissionId: string | null;
  onSelectMission: (mission: Mission) => void;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markersRef = useRef<maplibregl.Marker[]>([]);
  const [tileFallback, setTileFallback] = useState(false);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || tileFallback) return;

    let map: maplibregl.Map;
    try {
      map = new maplibregl.Map({
        container: el,
        style: MAP_STYLE,
        center: MUMBAI_CENTER,
        zoom: 10.6,
        attributionControl: { compact: true },
      });
    } catch {
      setTileFallback(true);
      return;
    }

    map.addControl(new maplibregl.NavigationControl({ showCompass: true }), 'top-right');

    const failTimer = window.setTimeout(() => {
      if (!map.loaded()) {
        setTileFallback(true);
      }
    }, 6500);

    map.on('load', () => {
      window.clearTimeout(failTimer);
    });

    map.on('error', () => {
      window.clearTimeout(failTimer);
      setTileFallback(true);
    });

    mapRef.current = map;

    return () => {
      window.clearTimeout(failTimer);
      markersRef.current.forEach((m) => m.remove());
      markersRef.current = [];
      map.remove();
      mapRef.current = null;
    };
  }, [tileFallback]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || tileFallback) return;

    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    // Exclusion zones (safety governance)
    locations
      .filter((loc) => loc.is_exclusion_zone)
      .forEach((loc) => {
        const el = document.createElement('button');
        el.type = 'button';
        el.className =
          'w-8 h-8 rounded-full border-2 border-rose-400 bg-rose-500/25 text-rose-200 flex items-center justify-center text-xs font-bold shadow-lg';
        el.title = `${loc.name} — Safety Exclusion Zone`;
        el.innerText = '!';
        const marker = new maplibregl.Marker({ element: el })
          .setLngLat([loc.lng, loc.lat])
          .setPopup(
            new maplibregl.Popup({ offset: 14 }).setHTML(
              `<div style="max-width:220px"><strong style="color:#fda4af">RESTRICTED ZONE</strong><div style="font-size:12px;margin-top:4px">${loc.name}</div><div style="font-size:11px;color:#cbd5e1;margin-top:4px">${loc.description || ''}</div></div>`
            )
          )
          .addTo(map);
        markersRef.current.push(marker);
      });

    // Mission pins
    missions.forEach((mission) => {
      if (!mission.location) return;
      const el = document.createElement('button');
      el.type = 'button';
      const isSelected = mission.id === selectedMissionId;
      const colorClass = mission.is_sponsored
        ? 'bg-[#f5c542] text-[#030712] border-amber-200'
        : 'bg-[#00e5ff] text-[#030712] border-cyan-100';
      el.className = `${colorClass} ${isSelected ? 'scale-125 ring-4 ring-white/40' : ''} w-8 h-8 rounded-full border-2 font-bold text-xs flex items-center justify-center shadow-xl transition-transform cursor-pointer`;
      el.title = mission.title;
      el.setAttribute('aria-label', `${mission.title} (${mission.reward_xp} XP)`);
      el.innerText = mission.is_sponsored ? 'S' : 'M';
      el.addEventListener('click', () => onSelectMission(mission));

      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([mission.location.lng, mission.location.lat])
        .addTo(map);
      markersRef.current.push(marker);
    });

    // Player approximate location marker (privacy rounded)
    if (playerApproxCoords) {
      const el = document.createElement('div');
      el.className = 'w-5 h-5 rounded-full bg-emerald-400 border-2 border-white shadow-[0_0_0_8px_rgba(52,211,153,0.22)]';
      el.title = 'Your approximate location (~400m privacy grid)';
      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([playerApproxCoords.lng, playerApproxCoords.lat])
        .addTo(map);
      markersRef.current.push(marker);
    }
  }, [missions, locations, playerApproxCoords, selectedMissionId, onSelectMission, tileFallback]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || tileFallback || !selectedMissionId) return;
    const m = missions.find((x) => x.id === selectedMissionId);
    if (m?.location) {
      map.flyTo({ center: [m.location.lng, m.location.lat], zoom: 12.6, duration: 800 });
    }
  }, [selectedMissionId, missions, tileFallback]);

  if (tileFallback) {
    return (
      <TacticalFallbackMap
        missions={missions}
        locations={locations}
        playerApproxCoords={playerApproxCoords}
        selectedMissionId={selectedMissionId}
        onSelectMission={onSelectMission}
        onRetryTiles={() => setTileFallback(false)}
      />
    );
  }

  return (
    <div className="relative w-full h-full min-h-[420px] rounded-2xl overflow-hidden border border-sky-300/25 bg-[#050b18]">
      <div ref={containerRef} className="w-full h-full min-h-[420px]" />
      <div className="absolute top-3 left-3 eb-panel rounded-xl px-3 py-2 text-[11px] flex flex-wrap items-center gap-3 pointer-events-none">
        <span className="inline-flex items-center gap-1.5 text-cyan-200">
          <span className="w-2.5 h-2.5 rounded-full bg-[#00e5ff]" /> Mission
        </span>
        <span className="inline-flex items-center gap-1.5 text-amber-200">
          <span className="w-2.5 h-2.5 rounded-full bg-[#f5c542]" /> Sponsored
        </span>
        <span className="inline-flex items-center gap-1.5 text-rose-200">
          <span className="w-2.5 h-2.5 rounded-full bg-rose-500" /> Safety Exclusion
        </span>
        {playerApproxCoords && (
          <span className="inline-flex items-center gap-1.5 text-emerald-200">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-400" /> Approx You
          </span>
        )}
      </div>
    </div>
  );
}

/** Graceful interactive SVG fallback map if external OSM/Carto basemap tiles are offline or blocked */
function TacticalFallbackMap({
  missions,
  locations,
  playerApproxCoords,
  selectedMissionId,
  onSelectMission,
  onRetryTiles,
}: {
  missions: Mission[];
  locations: WorldLocation[];
  playerApproxCoords: { lat: number; lng: number } | null;
  selectedMissionId: string | null;
  onSelectMission: (mission: Mission) => void;
  onRetryTiles: () => void;
}) {
  const minLat = 18.88;
  const maxLat = 19.26;
  const minLng = 72.76;
  const maxLng = 73.02;

  const toPct = (lat: number, lng: number) => ({
    x: Math.max(6, Math.min(94, ((lng - minLng) / (maxLng - minLng)) * 100)),
    y: Math.max(8, Math.min(92, ((maxLat - lat) / (maxLat - minLat)) * 100)),
  });

  return (
    <div className="relative w-full h-full min-h-[420px] rounded-2xl overflow-hidden border border-sky-300/25 bg-[#061126] p-4 flex flex-col justify-between">
      {/* Decorative Mumbai coastline contour silhouette */}
      <svg
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        className="absolute inset-0 w-full h-full opacity-40 pointer-events-none"
        aria-hidden="true"
      >
        <defs>
          <radialGradient id="eb-sea" cx="30%" cy="50%" r="70%">
            <stop offset="0%" stopColor="#0c264a" />
            <stop offset="100%" stopColor="#050b18" />
          </radialGradient>
        </defs>
        <rect width="100" height="100" fill="url(#eb-sea)" />
        <path
          d="M 28 100 L 22 86 L 26 74 L 22 58 L 20 40 L 26 22 L 42 8 L 78 0 L 100 0 L 100 100 Z"
          fill="#0b1d38"
          stroke="rgba(125,211,252,0.35)"
          strokeWidth="0.6"
        />
        <text x="5" y="72" fill="#7dd3fc" fontSize="3.2" opacity="0.5" fontFamily="monospace">
          ARABIAN SEA
        </text>
      </svg>

      {/* Top fallback banner */}
      <div className="relative z-10 flex flex-wrap items-center justify-between gap-2 eb-panel rounded-xl px-3 py-2 text-xs">
        <span className="inline-flex items-center gap-1.5 text-amber-200">
          <AlertTriangle className="w-3.5 h-3.5" />
          Tactical Coordinate View (External map tiles unavailable — using live DB coordinates)
        </span>
        <button
          type="button"
          onClick={onRetryTiles}
          className="text-cyan-300 hover:underline font-medium"
        >
          Retry Map Tiles
        </button>
      </div>

      {/* Pins layer */}
      <div className="relative flex-1 my-3 min-h-[280px]">
        {locations
          .filter((l) => l.is_exclusion_zone)
          .map((loc) => {
            const p = toPct(loc.lat, loc.lng);
            return (
              <div
                key={loc.id}
                style={{ left: `${p.x}%`, top: `${p.y}%` }}
                className="absolute -translate-x-1/2 -translate-y-1/2 flex flex-col items-center pointer-events-none"
                title={loc.name}
              >
                <div className="w-10 h-10 rounded-full border-2 border-dashed border-rose-400/80 bg-rose-500/20 flex items-center justify-center text-rose-200">
                  <ShieldAlert className="w-4 h-4" />
                </div>
                <span className="mt-0.5 text-[10px] font-mono text-rose-200 bg-[#050b18]/90 px-1.5 rounded">
                  Exclusion
                </span>
              </div>
            );
          })}

        {missions.map((mission) => {
          if (!mission.location) return null;
          const p = toPct(mission.location.lat, mission.location.lng);
          const selected = mission.id === selectedMissionId;
          return (
            <button
              key={mission.id}
              type="button"
              onClick={() => onSelectMission(mission)}
              style={{ left: `${p.x}%`, top: `${p.y}%` }}
              className="absolute -translate-x-1/2 -translate-y-1/2 flex flex-col items-center group"
            >
              <span
                className={`w-8 h-8 rounded-full border-2 flex items-center justify-center shadow-lg transition-transform ${
                  selected ? 'scale-125 ring-4 ring-white/30' : 'group-hover:scale-110'
                } ${
                  mission.is_sponsored
                    ? 'bg-[#f5c542] text-[#030712] border-amber-100'
                    : 'bg-[#00e5ff] text-[#030712] border-cyan-100'
                }`}
              >
                <MapPin className="w-4 h-4" />
              </span>
              <span className="mt-1 whitespace-nowrap text-[10px] font-medium text-slate-100 bg-[#050b18]/90 border border-sky-300/25 px-1.5 py-0.5 rounded">
                {mission.location.zone_name}
              </span>
            </button>
          );
        })}

        {playerApproxCoords && (
          <div
            style={{
              left: `${toPct(playerApproxCoords.lat, playerApproxCoords.lng).x}%`,
              top: `${toPct(playerApproxCoords.lat, playerApproxCoords.lng).y}%`,
            }}
            className="absolute -translate-x-1/2 -translate-y-1/2"
            title="Your approximate location (~400m privacy grid)"
          >
            <div className="w-4 h-4 rounded-full bg-emerald-400 border-2 border-white shadow-[0_0_0_6px_rgba(52,211,153,0.25)]" />
          </div>
        )}
      </div>

      <div className="relative z-10 text-[11px] font-mono text-slate-300 flex justify-between">
        <span>Mumbai Pilot Bounds: 18.88°N – 19.26°N</span>
        <span>MapLibre GL JS ready · OSM attribution required in prod</span>
      </div>
    </div>
  );
}
