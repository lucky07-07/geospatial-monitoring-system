import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Map as MapGL, Source, Layer } from 'react-map-gl/maplibre';
import 'maplibre-gl/dist/maplibre-gl.css';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
  BarChart,
  Bar,
  LineChart,
  Line,
} from 'recharts';

import GlassPanel from '../components/GlassPanel.jsx';
import MetricCard from '../components/MetricCard.jsx';
import { usePredictions } from '../hooks/usePredictions.js';
import { useMLStatus, usePredictionHistory } from '../hooks/useMLStatus.js';
import {
  useAnalyticsSummary,
  useAnalyticsHotspots,
  useAnalyticsRisk,
  useRiskModel,
} from '../hooks/useAnalytics.js';
import { classifySatellite } from '../utils/categories.js';

const MAP_STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';

const heatmapLayer = {
  id: 'heat',
  type: 'heatmap',
  source: 'tracks',
  maxzoom: 9,
  paint: {
    'heatmap-weight': ['coalesce', ['get', 'w'], 1],
    'heatmap-intensity': ['interpolate', ['linear'], ['zoom'], 0, 1, 9, 3],
    'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 0, 14, 9, 34],
    'heatmap-color': [
      'interpolate', ['linear'], ['heatmap-density'],
      0,   'rgba(34, 211, 238, 0)',
      0.2, 'rgba(34, 211, 238, 0.4)',
      0.4, 'rgba(94, 234, 212, 0.6)',
      0.6, 'rgba(251, 191, 36, 0.7)',
      0.8, 'rgba(251, 113, 36, 0.85)',
      1,   'rgba(248, 113, 113, 1)',
    ],
    'heatmap-opacity': 0.78,
  },
};

function fmtTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '—';
  return d.toISOString().slice(11, 19) + 'Z';
}

function ageSeconds(iso) {
  if (!iso) return null;
  const t = Date.parse(iso);
  if (Number.isNaN(t)) return null;
  return Math.max(0, Math.round((Date.now() - t) / 1000));
}

function severityColor(sev) {
  return { high: '#f43f5e', medium: '#fb923c', low: '#fbbf24' }[sev] || '#94a3b8';
}

export default function AnalyticsMode({ satellite, aircraft, weather, rates, history }) {
  // --- Domain heatmap + horizon -----------------------------------------
  const [heatDomain, setHeatDomain] = useState('aircraft');
  const [horizon, setHorizon] = useState('current'); // 'current' | 'predicted'
  const [viewState, setViewState] = useState({
    longitude: 5, latitude: 25, zoom: 1.4, pitch: 0, bearing: 0,
  });

  const satPred = usePredictions('satellite', { intervalMs: 15000 });
  const acPred = usePredictions('aircraft', { intervalMs: 15000 });
  const { status: mlStatus } = useMLStatus({ intervalMs: 30000 });

  const satHistory = usePredictionHistory('satellite', { minutes: 30, intervalMs: 30000 });
  const acHistory = usePredictionHistory('aircraft', { minutes: 30, intervalMs: 30000 });

  // --- Phase 5 · Spark analytics (read-only, additive) -------------------
  const { summary: sparkSummary } = useAnalyticsSummary({ intervalMs: 30000 });
  const sparkHotspots = useAnalyticsHotspots('aircraft', { intervalMs: 30000, limit: 6 });
  const sparkRisk = useAnalyticsRisk('aircraft', { intervalMs: 30000, limit: 10 });
  const riskModel = useRiskModel({ intervalMs: 60000 });
  const sparkActive = !!(sparkSummary && (
    (sparkSummary.counts?.aggregates ?? 0) +
    (sparkSummary.counts?.hotspots ?? 0) +
    (sparkSummary.counts?.anomalies ?? 0) +
    (sparkSummary.counts?.risk_cells ?? 0)
  ) > 0);

  // --- Density heatmap geojson (current or predicted) -------------------
  const heatGeoJson = useMemo(() => {
    let cells = null;
    if (heatDomain === 'aircraft' && acPred.prediction?.density?.cells) {
      cells = acPred.prediction.density.cells;
    } else if (heatDomain === 'satellite' && satPred.prediction?.density?.cells) {
      cells = satPred.prediction.density.cells;
    }
    if (cells && cells.length) {
      return {
        type: 'FeatureCollection',
        features: cells
          .map((c) => {
            const w = horizon === 'predicted' ? (c.predicted || 0) : (c.count || 0);
            if (!w) return null;
            return {
              type: 'Feature',
              properties: { w },
              geometry: { type: 'Point', coordinates: [c.lon, c.lat] },
            };
          })
          .filter(Boolean),
      };
    }
    // fall back to current entity positions
    const src =
      heatDomain === 'satellite' ? satellite :
      heatDomain === 'aircraft' ? aircraft :
      weather;
    return {
      type: 'FeatureCollection',
      features: src
        .filter((e) => e.position)
        .map((e) => ({
          type: 'Feature',
          properties: { w: 1 },
          geometry: { type: 'Point', coordinates: [e.position.longitude, e.position.latitude] },
        })),
    };
  }, [heatDomain, horizon, satellite, aircraft, weather, satPred.prediction, acPred.prediction]);

  // --- Existing per-domain analytics (preserved) ------------------------
  const categoryBreakdown = useMemo(() => {
    const buckets = new Map();
    satellite.forEach((e) => {
      const c = classifySatellite(e.payload?.name);
      buckets.set(c.label, (buckets.get(c.label) || 0) + 1);
    });
    return Array.from(buckets.entries()).map(([label, count]) => ({ label, count }));
  }, [satellite]);

  const countryBreakdown = useMemo(() => {
    const buckets = new Map();
    aircraft.forEach((e) => {
      const c = e.payload?.origin_country || 'Unknown';
      buckets.set(c, (buckets.get(c) || 0) + 1);
    });
    return Array.from(buckets.entries())
      .map(([country, count]) => ({ country, count }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 8);
  }, [aircraft]);

  const altitudeBuckets = useMemo(() => {
    const bins = [0, 1, 3, 6, 9, 12, 14];
    const counts = bins.map((b, i) => ({
      bin: i === bins.length - 1 ? `${b}+` : `${b}-${bins[i + 1]}`,
      count: 0,
    }));
    aircraft.forEach((e) => {
      const km = (e.position?.altitude_m || 0) / 1000;
      for (let i = bins.length - 1; i >= 0; i--) {
        if (km >= bins[i]) { counts[i].count += 1; break; }
      }
    });
    return counts;
  }, [aircraft]);

  // --- AI Alert feed: merged anomalies + conjunctions, severity-ranked --
  const alertFeed = useMemo(() => {
    const sev = (s) => ({ high: 3, medium: 2, low: 1 }[s] || 0);
    const items = [];
    for (const a of satPred.prediction?.anomalies || []) {
      items.push({
        type: 'anomaly', domain: 'satellite',
        label: a.name || `NORAD ${a.norad_id}`,
        detail: a.reason, severity: a.severity, score: a.score,
      });
    }
    for (const c of satPred.prediction?.conjunctions || []) {
      items.push({
        type: 'conjunction', domain: 'satellite',
        label: `${c.a?.name} ↔ ${c.b?.name}`,
        detail: `min ${c.min_distance_km} km · TCA ${c.tca_minutes} min`,
        severity: c.severity, score: c.risk,
      });
    }
    for (const a of acPred.prediction?.anomalies || []) {
      items.push({
        type: 'anomaly', domain: 'aircraft',
        label: a.name || a.icao24,
        detail: a.reason, severity: a.severity, score: a.score,
      });
    }
    items.sort((x, y) => (sev(y.severity) - sev(x.severity)) || (y.score - x.score));
    return items;
  }, [satPred.prediction, acPred.prediction]);

  // --- Timeline/replay state --------------------------------------------
  const [tlDomain, setTlDomain] = useState('aircraft');
  const tlHistory = tlDomain === 'aircraft' ? acHistory.history : satHistory.history;
  const [tlPlaying, setTlPlaying] = useState(false);
  const [tlIndex, setTlIndex] = useState(0);
  const tlPlayingRef = useRef(tlPlaying);
  tlPlayingRef.current = tlPlaying;
  // when new history arrives, snap to latest entry unless user is scrubbing
  useEffect(() => {
    if (tlHistory.length) setTlIndex(tlHistory.length - 1);
  }, [tlHistory.length]);
  useEffect(() => {
    if (!tlPlaying) return undefined;
    const id = setInterval(() => {
      setTlIndex((i) => {
        if (!tlHistory.length) return 0;
        const next = i + 1;
        return next >= tlHistory.length ? 0 : next;
      });
    }, 800);
    return () => clearInterval(id);
  }, [tlPlaying, tlHistory.length]);

  const tlSnapshot = tlHistory[tlIndex];

  const tlSeries = useMemo(() =>
    tlHistory.map((s, i) => ({
      i,
      t: s.generated_at,
      anomalies: s.counts?.anomalies || 0,
      conjunctions: s.counts?.conjunctions || 0,
      density: s.density_peak?.predicted || 0,
    })),
    [tlHistory],
  );

  // --- Cross-domain: weather × air density ------------------------------
  const crossDomain = useMemo(() => {
    if (!weather.length) return [];
    return weather.map((w) => {
      const wlon = w.position?.longitude;
      const wlat = w.position?.latitude;
      let nearby = 0;
      if (wlon != null && wlat != null) {
        for (const a of aircraft) {
          if (!a.position) continue;
          const dlon = a.position.longitude - wlon;
          const dlat = a.position.latitude - wlat;
          if (dlon * dlon + dlat * dlat < 100) nearby += 1; // ~10° box
        }
      }
      return {
        name: w.payload?.station_name,
        temp: w.payload?.temperature_c,
        wind: w.payload?.wind_speed_ms,
        cloud: w.payload?.cloud_cover_pct,
        nearby_aircraft: nearby,
      };
    });
  }, [weather, aircraft]);

  // --- AI Operational Intelligence row ----------------------------------
  const aiOpsSummary = useMemo(() => {
    const sat = satPred.prediction;
    const ac = acPred.prediction;
    return [
      { domain: 'satellite', label: 'Satellite intelligence', pred: sat },
      { domain: 'aircraft', label: 'Aircraft intelligence', pred: ac },
    ];
  }, [satPred.prediction, acPred.prediction]);

  return (
    <div className="mode-fade" style={{ position: 'absolute', inset: 0, padding: 16, overflow: 'auto' }}>
      <div className="analytics-grid">

        {/* Row 1 — top KPIs */}
        <GlassPanel title="Live counts" className="ai-glow" style={{ gridColumn: 'span 3' }}>
          <div className="metric-grid">
            <MetricCard label="Satellites" value={satellite.length} accent="var(--sat)" />
            <MetricCard label="Aircraft" value={aircraft.length} accent="var(--ac)" />
            <MetricCard label="Weather" value={weather.length} accent="var(--wx)" />
            <MetricCard label="Total" value={satellite.length + aircraft.length + weather.length} sub="active tracks" />
          </div>
        </GlassPanel>

        <GlassPanel title="Stream rate" style={{ gridColumn: 'span 4' }}>
          <div className="metric-grid three">
            <MetricCard label="SAT ev/s" value={rates.satellite.toFixed(1)} accent="var(--sat)" />
            <MetricCard label="AIR ev/s" value={rates.aircraft.toFixed(1)} accent="var(--ac)" />
            <MetricCard label="WX ev/s" value={rates.weather.toFixed(2)} accent="var(--wx)" />
          </div>
        </GlassPanel>

        <GlassPanel title="Ingestion · 60s" style={{ gridColumn: 'span 5' }}>
          <div style={{ height: 130 }}>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={history} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="t" hide />
                <YAxis />
                <Tooltip />
                <Area type="monotone" dataKey="aircraft" stackId="1" stroke="#34d399" fill="#34d39955" />
                <Area type="monotone" dataKey="satellite" stackId="1" stroke="#60a5fa" fill="#60a5fa55" />
                <Area type="monotone" dataKey="weather" stackId="1" stroke="#fbbf24" fill="#fbbf2455" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </GlassPanel>

        {/* Row 2 — AI operational intelligence strip */}
        <GlassPanel
          title="AI Operational Intelligence"
          className="ai-glow"
          right={mlStatus ? (
            <span className="mono dim" style={{ fontSize: 10 }}>
              {mlStatus.trained_models}/{mlStatus.total_tasks} trained · {fmtTime(mlStatus.checked_at)}
            </span>
          ) : null}
          style={{ gridColumn: 'span 12' }}
        >
          <div className="ai-ops-grid">
            {(mlStatus?.tasks || []).map((t) => (
              <div key={t.key} className={`ai-task ${t.trained ? 'trained' : 'baseline'}`}>
                <div className="ai-task-head">
                  <span className={`status-dot ${t.trained ? 'on' : ''}`} />
                  <span className="ai-task-title">{t.task}</span>
                </div>
                <div className="ai-task-model mono">{t.active_model}</div>
                <div className="ai-task-meta dim">
                  {t.trained
                    ? `trained · ${fmtTime(t.trained_at)}`
                    : `baseline · arch ready: ${t.kind}`}
                </div>
              </div>
            ))}
          </div>
          {/* per-domain prediction freshness summary */}
          <div className="ai-ops-summary">
            {aiOpsSummary.map(({ domain, label, pred }) => (
              <div key={domain} className="ai-ops-card">
                <div className="ai-ops-label">{label}</div>
                {!pred && <div className="dim">warming up…</div>}
                {pred && (
                  <>
                    <div className="mono">
                      forecasts <b>{pred.counts?.forecasts ?? 0}</b> ·
                      {' '}anomalies <b style={{ color: '#a78bfa' }}>{pred.counts?.anomalies ?? 0}</b>
                      {pred.counts?.conjunctions != null && (
                        <> · conj <b style={{ color: '#f87171' }}>{pred.counts.conjunctions}</b></>
                      )}
                    </div>
                    <div className="dim" style={{ fontSize: 10 }}>
                      {Object.entries(pred.model || {}).map(([k, v]) => (
                        <span key={k} style={{ marginRight: 8 }}>{k}=<b>{v}</b></span>
                      ))}
                    </div>
                    <div className="dim" style={{ fontSize: 10 }}>
                      generated {fmtTime(pred.generated_at)} ·{' '}
                      age {ageSeconds(pred.generated_at) ?? '—'} s
                    </div>
                  </>
                )}
              </div>
            ))}
          </div>
        </GlassPanel>

        {/* Row 3 — AI alert feed */}
        <GlassPanel
          title="AI Alert feed · severity-ranked"
          right={<span className="mono dim" style={{ fontSize: 10 }}>{alertFeed.length} active</span>}
          style={{ gridColumn: 'span 12' }}
        >
          <ul className="alert-feed">
            {alertFeed.slice(0, 12).map((it, i) => (
              <li key={i} className={`alert-row severity-${it.severity || 'low'}`}>
                <span className="severity-bar" style={{ background: severityColor(it.severity) }} />
                <span className="alert-domain">{it.domain.toUpperCase()}</span>
                <span className="alert-type">{it.type}</span>
                <span className="alert-label">{it.label}</span>
                <span className="alert-detail dim">{it.detail}</span>
                <span className="alert-score mono">
                  {it.severity?.toUpperCase()} · {Number(it.score || 0).toFixed(2)}
                </span>
              </li>
            ))}
            {alertFeed.length === 0 && <li className="dim">no active alerts</li>}
          </ul>
        </GlassPanel>

        {/* Row 4 — Heatmap with horizon control */}
        <GlassPanel
          title={`Congestion · ${heatDomain} · ${horizon}`}
          right={
            <div className="chip-row">
              {['satellite', 'aircraft', 'weather'].map((d) => (
                <span
                  key={d}
                  className={`chip ${heatDomain === d ? 'active' : ''}`}
                  onClick={() => setHeatDomain(d)}
                  style={heatDomain === d ? {
                    background: d === 'satellite' ? 'var(--sat)' : d === 'aircraft' ? 'var(--ac)' : 'var(--wx)',
                    color: '#040818',
                  } : undefined}
                >
                  {d}
                </span>
              ))}
              <span className="sep" style={{ width: 1, height: 16, background: 'var(--border)', margin: '0 6px' }} />
              {['current', 'predicted'].map((h) => (
                <span
                  key={h}
                  className={`chip ${horizon === h ? 'active' : ''}`}
                  onClick={() => setHorizon(h)}
                  style={horizon === h ? { background: '#22d3ee', color: '#040818' } : undefined}
                  title={h === 'predicted' ? `+${(heatDomain === 'satellite' ? satPred.prediction : acPred.prediction)?.horizon_minutes ?? '?'} min` : 'now'}
                >
                  {h}
                </span>
              ))}
            </div>
          }
          style={{ gridColumn: 'span 8', minHeight: 420 }}
        >
          <div style={{ position: 'relative', height: 380, borderRadius: 8, overflow: 'hidden' }}>
            <MapGL
              mapStyle={MAP_STYLE}
              {...viewState}
              onMove={(e) => setViewState(e.viewState)}
              style={{ position: 'absolute', inset: 0 }}
              attributionControl={false}
            >
              <Source id="tracks" type="geojson" data={heatGeoJson}>
                <Layer {...heatmapLayer} />
              </Source>
            </MapGL>
          </div>
        </GlassPanel>

        <GlassPanel title="Aircraft altitude · km" style={{ gridColumn: 'span 4', minHeight: 200 }}>
          <div style={{ height: 380 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={altitudeBuckets} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="bin" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="count" fill="#34d399" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassPanel>

        {/* Row 5 — breakdowns + conjunction risk */}
        <GlassPanel title="Top countries" style={{ gridColumn: 'span 4', minHeight: 240 }}>
          <div style={{ height: 220 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={countryBreakdown} layout="vertical" margin={{ top: 4, right: 8, bottom: 0, left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" />
                <YAxis type="category" dataKey="country" width={90} />
                <Tooltip />
                <Bar dataKey="count" fill="#22d3ee" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassPanel>

        <GlassPanel title="Satellite categories" style={{ gridColumn: 'span 4', minHeight: 240 }}>
          <div style={{ height: 220 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={categoryBreakdown} layout="vertical" margin={{ top: 4, right: 8, bottom: 0, left: 30 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" />
                <YAxis type="category" dataKey="label" width={90} />
                <Tooltip />
                <Bar dataKey="count" fill="#a78bfa" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </GlassPanel>

        <GlassPanel
          title="Conjunction risk"
          right={<span className="mono dim" style={{ fontSize: 10 }}>satellite</span>}
          style={{ gridColumn: 'span 4', minHeight: 240 }}
        >
          <ul className="risk-list">
            {(satPred.prediction?.conjunctions || []).slice(0, 6).map((c, i) => (
              <li key={i} className={`risk-row severity-${c.severity}`}>
                <span className="severity-bar" style={{ background: severityColor(c.severity) }} />
                <span className="risk-label">{c.a?.name} ↔ {c.b?.name}</span>
                <div className="risk-bar">
                  <div className="risk-fill" style={{ width: `${Math.round((c.risk || 0) * 100)}%`, background: severityColor(c.severity) }} />
                </div>
                <span className="risk-meta mono">{c.min_distance_km} km · {c.tca_minutes} min</span>
              </li>
            ))}
            {(satPred.prediction?.conjunctions || []).length === 0 && (
              <li className="dim">no conjunctions within threshold</li>
            )}
          </ul>
        </GlassPanel>

        {/* Row 6 — anomaly analytics + weather snapshot + cross-domain */}
        <GlassPanel
          title="Anomaly analytics"
          right={<span className="mono dim" style={{ fontSize: 10 }}>last 30 min</span>}
          style={{ gridColumn: 'span 8', minHeight: 240 }}
        >
          <div className="metric-grid three" style={{ marginBottom: 10 }}>
            <MetricCard label="Active · satellite" value={satPred.prediction?.counts?.anomalies ?? '—'} accent="#60a5fa" />
            <MetricCard label="Active · aircraft" value={acPred.prediction?.counts?.anomalies ?? '—'} accent="#34d399" />
            <MetricCard label="Active · total" value={
              (satPred.prediction?.counts?.anomalies ?? 0) + (acPred.prediction?.counts?.anomalies ?? 0)
            } accent="#a78bfa" />
          </div>
          <div style={{ height: 130 }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={(acHistory.history.length ? acHistory.history : satHistory.history).map((s, i) => ({
                  i,
                  anomalies: s.counts?.anomalies || 0,
                  conjunctions: s.counts?.conjunctions || 0,
                }))}
                margin={{ top: 4, right: 4, bottom: 0, left: -20 }}
              >
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="i" hide />
                <YAxis />
                <Tooltip />
                <Line type="monotone" dataKey="anomalies" stroke="#a78bfa" dot={false} strokeWidth={1.8} />
                <Line type="monotone" dataKey="conjunctions" stroke="#f87171" dot={false} strokeWidth={1.4} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </GlassPanel>

        <GlassPanel title="Weather snapshot" style={{ gridColumn: 'span 4', minHeight: 240 }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {weather.slice(0, 8).map((e) => (
              <div key={e.payload?.station_code} className="metric-card" style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
                <div style={{ flex: 1 }}>
                  <div className="label">{e.payload?.station_name}</div>
                  <div className="sub">wind {e.payload?.wind_speed_ms ?? '—'} m/s · {e.payload?.humidity_pct ?? '—'}% RH</div>
                </div>
                <div className="value">{e.payload?.temperature_c?.toFixed?.(1)}°C</div>
              </div>
            ))}
          </div>
        </GlassPanel>

        {/* Row 7 — weather × airspace cross-domain */}
        <GlassPanel
          title="Cross-domain · Weather × Airspace"
          style={{ gridColumn: 'span 12', minHeight: 180 }}
        >
          <div className="cross-domain-grid">
            {crossDomain.map((c, i) => (
              <div key={i} className="cross-card">
                <div className="cross-name">{c.name}</div>
                <div className="cross-row">
                  <span className="dim">temp</span>
                  <b>{c.temp?.toFixed?.(1) ?? '—'}°C</b>
                </div>
                <div className="cross-row">
                  <span className="dim">wind</span>
                  <b>{c.wind ?? '—'} m/s</b>
                </div>
                <div className="cross-row">
                  <span className="dim">cloud</span>
                  <b>{c.cloud ?? '—'}%</b>
                </div>
                <div className="cross-row cross-impact">
                  <span className="dim">aircraft ~10° around</span>
                  <b style={{ color: 'var(--ac)' }}>{c.nearby_aircraft}</b>
                </div>
              </div>
            ))}
            {crossDomain.length === 0 && <div className="dim">no weather stations yet</div>}
          </div>
        </GlassPanel>

        {/* Row 8 — timeline / replay */}
        <GlassPanel
          title="Timeline · prediction replay"
          right={
            <div className="chip-row">
              {['aircraft', 'satellite'].map((d) => (
                <span
                  key={d}
                  className={`chip ${tlDomain === d ? 'active' : ''}`}
                  onClick={() => setTlDomain(d)}
                  style={tlDomain === d ? {
                    background: d === 'aircraft' ? 'var(--ac)' : 'var(--sat)',
                    color: '#040818',
                  } : undefined}
                >
                  {d}
                </span>
              ))}
            </div>
          }
          style={{ gridColumn: 'span 12', minHeight: 220 }}
        >
          {tlHistory.length === 0 && (
            <div className="dim">no prediction history yet — first cycle still landing in PostGIS.</div>
          )}
          {tlHistory.length > 0 && (
            <>
              <div className="tl-controls">
                <button className="chip" onClick={() => setTlPlaying((p) => !p)}>
                  {tlPlaying ? '❚❚ Pause' : '▶ Play'}
                </button>
                <input
                  type="range" min={0} max={Math.max(0, tlHistory.length - 1)} step={1}
                  value={tlIndex}
                  onChange={(e) => { setTlPlaying(false); setTlIndex(parseInt(e.target.value, 10)); }}
                  style={{ flex: 1, accentColor: 'var(--accent)' }}
                />
                <span className="mono dim" style={{ fontSize: 11 }}>
                  {tlSnapshot ? fmtTime(tlSnapshot.generated_at) : '—'} · {tlIndex + 1}/{tlHistory.length}
                </span>
              </div>
              <div style={{ height: 110, marginTop: 8 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={tlSeries} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="i" hide />
                    <YAxis />
                    <Tooltip />
                    <Area type="monotone" dataKey="density" stroke="#22d3ee" fill="#22d3ee44" />
                    <Area type="monotone" dataKey="anomalies" stroke="#a78bfa" fill="#a78bfa44" />
                    <Area type="monotone" dataKey="conjunctions" stroke="#f87171" fill="#f8717144" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
              {tlSnapshot && (
                <div className="tl-snapshot">
                  <div className="mono dim" style={{ fontSize: 10, marginBottom: 4 }}>
                    {fmtTime(tlSnapshot.generated_at)} ·{' '}
                    {Object.entries(tlSnapshot.model || {}).map(([k, v]) => (
                      <span key={k} style={{ marginRight: 8 }}>{k}=<b>{v}</b></span>
                    ))}
                  </div>
                  <div className="metric-grid three">
                    <MetricCard
                      label="Anomalies"
                      value={tlSnapshot.counts?.anomalies ?? 0}
                      accent="#a78bfa"
                    />
                    <MetricCard
                      label="Conjunctions"
                      value={tlSnapshot.counts?.conjunctions ?? 0}
                      accent="#f87171"
                    />
                    <MetricCard
                      label="Density peak"
                      value={`${tlSnapshot.density_peak?.current ?? 0} → ${tlSnapshot.density_peak?.predicted ?? 0}`}
                      accent="var(--accent)"
                    />
                  </div>
                </div>
              )}
            </>
          )}
        </GlassPanel>

        {/* Row 9 — Spark analytics (Phase 5, additive) ------------------ */}
        <GlassPanel
          title="Spark analytics · streaming"
          className="ai-glow"
          right={
            <span className="mono dim" style={{ fontSize: 10 }}>
              {sparkActive
                ? `${sparkSummary?.counts?.aggregates ?? 0} agg · ${sparkSummary?.counts?.hotspots ?? 0} hotspots · ${sparkSummary?.counts?.anomalies ?? 0} anom · ${sparkSummary?.counts?.risk_cells ?? 0} risk`
                : 'warming up…'}
            </span>
          }
          style={{ gridColumn: 'span 12', minHeight: 220 }}
        >
          <div className="metric-grid three" style={{ marginBottom: 10 }}>
            <MetricCard
              label="MLlib hotspots · aircraft"
              value={sparkHotspots.length}
              accent="var(--accent)"
              sub={sparkHotspots[0] ? `top cluster ${sparkHotspots[0].member_count}` : 'KMeans (Spark MLlib)'}
            />
            <MetricCard
              label="XGB risk cells · aircraft"
              value={sparkRisk.length}
              accent="#f87171"
              sub={sparkRisk[0]?.model_kind || 'xgboost-spark / spark-gbt'}
            />
            <MetricCard
              label="Job runs · last 15m"
              value={sparkSummary?.recent_runs?.length ?? '—'}
              accent="#5eead4"
              sub={sparkSummary?.recent_runs?.[0]?.status || '—'}
            />
          </div>
          {/* Compact one-line summary of the trained XGBoost risk model.
              Sits inside the existing card — no new panel introduced. */}
          {riskModel && (
            <div
              className="ai-ops-card"
              style={{
                display: 'flex', alignItems: 'center', gap: 12, marginBottom: 10,
                fontSize: 11, flexWrap: 'wrap',
              }}
            >
              <span className="ai-ops-label" style={{ marginBottom: 0 }}>
                XGBoost risk model
              </span>
              {riskModel.status === 'trained' ? (
                <>
                  <span className="mono">
                    <span className="dim">kind</span>{' '}
                    <b style={{ color: 'var(--accent-2)' }}>{riskModel.model_kind}</b>
                  </span>
                  <span className="mono">
                    <span className="dim">RMSE</span>{' '}
                    <b>{Number(riskModel.metrics?.rmse ?? 0).toFixed(3)}</b>
                  </span>
                  <span className="mono">
                    <span className="dim">MAE</span>{' '}
                    <b>{Number(riskModel.metrics?.mae ?? 0).toFixed(3)}</b>
                  </span>
                  <span className="mono">
                    <span className="dim">R²</span>{' '}
                    <b style={{
                      color: (riskModel.metrics?.r2 ?? 0) >= 0.7 ? 'var(--ok)' : 'var(--warn)',
                    }}>
                      {Number(riskModel.metrics?.r2 ?? 0).toFixed(3)}
                    </b>
                  </span>
                  <span className="mono">
                    <span className="dim">n</span>{' '}
                    <b>{riskModel.metrics?.n_train ?? 0}</b>
                    <span className="dim">/</span>
                    <b>{riskModel.metrics?.n_test ?? 0}</b>
                  </span>
                  {riskModel.top_features?.[0] && (
                    <span className="mono" style={{ marginLeft: 'auto' }}>
                      <span className="dim">top feature</span>{' '}
                      <b style={{ color: 'var(--accent)' }}>
                        {riskModel.top_features[0].name}
                      </b>
                    </span>
                  )}
                </>
              ) : (
                <span className="dim">
                  {riskModel.status === 'untrained'
                    ? 'untrained — run `train_xgboost.py` inside geo-spark'
                    : `unavailable: ${riskModel.error || riskModel.status}`}
                </span>
              )}
            </div>
          )}
          <div className="spark-analytics-grid">
            <div className="spark-analytics-col">
              <div className="ai-ops-label">Top congestion hotspots</div>
              <ul className="entity-list" style={{ maxHeight: 160, overflow: 'auto' }}>
                {sparkHotspots.map((h, i) => (
                  <li key={`hs-${i}`}>
                    <span className="swatch" style={{ background: 'var(--accent)' }} />
                    <span className="label mono">
                      {h.center_lat?.toFixed?.(1)}, {h.center_lon?.toFixed?.(1)}
                    </span>
                    <span className="sub">{h.member_count} · r {h.radius_km?.toFixed?.(0)} km</span>
                  </li>
                ))}
                {sparkHotspots.length === 0 && <li className="dim">awaiting Spark cycle</li>}
              </ul>
            </div>
            <div className="spark-analytics-col">
              <div className="ai-ops-label">XGBoost risk cells · ranked</div>
              <ul className="risk-list">
                {sparkRisk.map((r, i) => (
                  <li key={`r-${i}`} className={`risk-row severity-${r.risk_band}`}>
                    <span className="severity-bar" style={{ background: severityColor(r.risk_band) }} />
                    <span className="risk-label mono">
                      {r.center_lat?.toFixed?.(1)}, {r.center_lon?.toFixed?.(1)}
                    </span>
                    <div className="risk-bar">
                      <div
                        className="risk-fill"
                        style={{
                          width: `${Math.min(100, Math.round((r.predicted_risk ?? 0) * 18))}%`,
                          background: severityColor(r.risk_band),
                        }}
                      />
                    </div>
                    <span className="risk-meta mono">d {r.current_density} · {r.risk_band}</span>
                  </li>
                ))}
                {sparkRisk.length === 0 && <li className="dim">awaiting Spark cycle</li>}
              </ul>
            </div>
          </div>
        </GlassPanel>

      </div>
    </div>
  );
}
