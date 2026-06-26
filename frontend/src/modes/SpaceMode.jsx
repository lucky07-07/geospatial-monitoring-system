import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Viewer,
  Entity,
  PointGraphics,
  PolylineGraphics,
  RectangleGraphics,
} from 'resium';
import { Cartesian3, Color, Ion, Rectangle } from 'cesium';

import GlassPanel from '../components/GlassPanel.jsx';
import MetricCard from '../components/MetricCard.jsx';
import { useEntityTrails } from '../hooks/useEntityTrails.js';
import { usePredictions } from '../hooks/usePredictions.js';
import { useRiskModel } from '../hooks/useAnalytics.js';
import { classifySatellite, SATELLITE_CATEGORIES } from '../utils/categories.js';

const cesiumToken = import.meta.env.VITE_CESIUM_TOKEN;
if (cesiumToken) Ion.defaultAccessToken = cesiumToken;

const EARTH_R_KM = 6371;
const CONJUNCTION_KM = 800;

function satKey(env) {
  return String(env?.payload?.norad_id ?? env?.event_id);
}

function inclination(tleLine2) {
  if (!tleLine2) return null;
  const v = parseFloat(tleLine2.substring(8, 16));
  return Number.isFinite(v) ? v : null;
}

function geoToEcef([lon, lat, altM]) {
  const r = EARTH_R_KM + (altM || 0) / 1000;
  const lo = (lon * Math.PI) / 180;
  const la = (lat * Math.PI) / 180;
  return [r * Math.cos(la) * Math.cos(lo), r * Math.cos(la) * Math.sin(lo), r * Math.sin(la)];
}

function ecefDistanceKm(a, b) {
  const dx = a[0] - b[0], dy = a[1] - b[1], dz = a[2] - b[2];
  return Math.sqrt(dx * dx + dy * dy + dz * dz);
}

function findConjunctions(entities, thresholdKm) {
  const points = entities.map((e) => {
    const p = e.position;
    return { env: e, ecef: geoToEcef([p.longitude, p.latitude, p.altitude_m || 0]) };
  });
  const pairs = [];
  for (let i = 0; i < points.length; i++) {
    for (let j = i + 1; j < points.length; j++) {
      const d = ecefDistanceKm(points[i].ecef, points[j].ecef);
      if (d <= thresholdKm) pairs.push({ a: points[i].env, b: points[j].env, distance: d });
    }
  }
  pairs.sort((x, y) => x.distance - y.distance);
  return pairs.slice(0, 12);
}

// Risk -> color for predicted conjunctions / anomalies.
function riskColor(severity, alpha = 0.75) {
  const map = { high: '#f43f5e', medium: '#fb923c', low: '#fbbf24' };
  return Color.fromCssColorString(map[severity] || '#fbbf24').withAlpha(alpha);
}

// Predicted-density color ramp on normalised intensity [0,1].
function densityColor(intensity) {
  const i = Math.max(0, Math.min(1, intensity));
  // cyan -> amber -> red
  const rgb =
    i < 0.5
      ? [Math.round(56 + (251 - 56) * (i / 0.5)),
         Math.round(189 + (191 - 189) * (i / 0.5)),
         Math.round(248 + (36 - 248) * (i / 0.5))]
      : [Math.round(251 + (244 - 251) * ((i - 0.5) / 0.5)),
         Math.round(191 + (63 - 191) * ((i - 0.5) / 0.5)),
         Math.round(36 + (94 - 36) * ((i - 0.5) / 0.5))];
  return Color.fromBytes(rgb[0], rgb[1], rgb[2], Math.round(40 + i * 140));
}

export default function SpaceMode({ entities, search, layers, onLayerChange }) {
  const viewerRef = useRef(null);
  const [selectedId, setSelectedId] = useState(null);
  const [category, setCategory] = useState('all');
  const [trailsOn, setTrailsOn] = useState(true);

  // AI / predictive layer toggles (local — predictions are SpaceMode-specific).
  const [aiForecast, setAiForecast] = useState(true);
  const [aiDensity, setAiDensity] = useState(true);
  const [aiConjOn, setAiConjOn] = useState(true);
  const [aiAnomalyOn, setAiAnomalyOn] = useState(true);

  const { prediction, error: predError, loading: predLoading } = usePredictions('satellite', {
    intervalMs: 15000,
  });
  const riskModel = useRiskModel({ intervalMs: 60000 });

  useEffect(() => {
    const v = viewerRef.current?.cesiumElement;
    if (!v) return;
    v.scene.globe.enableLighting = true;
    v.scene.skyAtmosphere.show = true;
    v.scene.globe.atmosphereSaturationShift = 0.1;
    v.scene.globe.atmosphereBrightnessShift = -0.05;
    v.scene.backgroundColor = Color.fromCssColorString('#03060f');
  }, []);

  const filtered = useMemo(() => {
    const q = (search || '').trim().toLowerCase();
    return entities.filter((e) => {
      const cat = classifySatellite(e.payload?.name);
      const passCat = category === 'all' || cat.id === category ||
        (category === 'active' && !['rocket'].includes(cat.id));
      if (!passCat) return false;
      if (!q) return true;
      const hay = `${e.payload?.name || ''} ${e.payload?.norad_id || ''}`.toLowerCase();
      return hay.includes(q);
    });
  }, [entities, category, search]);

  const { trails } = useEntityTrails(filtered, satKey, { maxPoints: 30, minDeltaDeg: 0.5 });

  const selected = useMemo(
    () => filtered.find((e) => satKey(e) === selectedId) || null,
    [filtered, selectedId],
  );

  // Live (client-side) conjunctions — kept; they show CURRENT proximity.
  const conjunctions = useMemo(
    () => (layers.conjunctions ? findConjunctions(filtered, CONJUNCTION_KM) : []),
    [filtered, layers.conjunctions],
  );

  // --- Predictive overlays from the ML service --------------------------
  const aiForecastPath = useMemo(() => {
    if (!aiForecast || !selectedId || !prediction?.forecasts) return null;
    const found = prediction.forecasts.find(
      (f) => String(f.norad_id) === String(selectedId),
    );
    if (!found || !found.path || found.path.length < 2) return null;
    return found;
  }, [prediction, aiForecast, selectedId]);

  const positionByNorad = useMemo(() => {
    const map = new Map();
    for (const e of filtered) map.set(String(e.payload?.norad_id), e);
    return map;
  }, [filtered]);

  const aiConjunctions = useMemo(() => {
    if (!aiConjOn || !prediction?.conjunctions) return [];
    return prediction.conjunctions
      .map((c) => {
        const a = positionByNorad.get(String(c.a.norad_id));
        const b = positionByNorad.get(String(c.b.norad_id));
        if (!a?.position || !b?.position) return null;
        return { ...c, aPos: a.position, bPos: b.position };
      })
      .filter(Boolean);
  }, [prediction, aiConjOn, positionByNorad]);

  const aiAnomalyEntries = useMemo(() => {
    if (!aiAnomalyOn || !prediction?.anomalies) return [];
    return prediction.anomalies
      .map((a) => {
        const e = positionByNorad.get(String(a.norad_id));
        return e?.position ? { ...a, pos: e.position, name: a.name || e.payload?.name } : null;
      })
      .filter(Boolean);
  }, [prediction, aiAnomalyOn, positionByNorad]);

  const aiDensityCells = useMemo(() => {
    if (!aiDensity || !prediction?.density?.cells) return [];
    const peak = Math.max(1, prediction.density.peak_predicted || 0);
    return prediction.density.cells
      .filter((c) => (c.predicted || 0) > 0)
      .map((c) => ({ ...c, intensity: (c.predicted || 0) / peak }));
  }, [prediction, aiDensity]);

  // Camera follow on selection change
  useEffect(() => {
    if (!selected) return;
    const v = viewerRef.current?.cesiumElement;
    if (!v) return;
    const p = selected.position;
    const target = Cartesian3.fromDegrees(p.longitude, p.latitude, (p.altitude_m || 0) + 5_000_000);
    v.camera.flyTo({ destination: target, duration: 1.5 });
  }, [selectedId]);

  return (
    <div className="mode-fade" style={{ position: 'absolute', inset: 0 }}>
      <Viewer
        full
        ref={viewerRef}
        timeline={false}
        animation={false}
        baseLayerPicker={false}
        geocoder={false}
        homeButton={false}
        sceneModePicker={false}
        navigationHelpButton={false}
        fullscreenButton={false}
        infoBox={false}
        selectionIndicator={false}
      >
        {/* Predicted-density grid cells (bottom of the visual stack) */}
        {aiDensityCells.map((c, i) => {
          const [w, s, e, n] = c.bounds;
          return (
            <Entity id={`ai-dens:${i}`} key={`ai-dens:${i}`}>
              <RectangleGraphics
                coordinates={Rectangle.fromDegrees(w, s, e, n)}
                material={densityColor(c.intensity)}
                outline={false}
              />
            </Entity>
          );
        })}

        {/* Satellite markers */}
        {filtered.map((e) => {
          const key = satKey(e);
          const p = e.position;
          if (!p) return null;
          const cat = classifySatellite(e.payload?.name);
          const isSel = key === selectedId;
          const color = Color.fromCssColorString(cat.color);
          return (
            <Entity
              id={`sat:${key}`}
              key={`sat:${key}`}
              name={e.payload?.name}
              position={Cartesian3.fromDegrees(p.longitude, p.latitude, p.altitude_m || 0)}
              onClick={() => setSelectedId(key)}
            >
              <PointGraphics
                pixelSize={isSel ? 12 : 7}
                color={isSel ? Color.WHITE : color}
                outlineColor={color}
                outlineWidth={isSel ? 3 : 1}
              />
            </Entity>
          );
        })}

        {/* Anomaly halos (transparent large rings around outlier satellites) */}
        {aiAnomalyEntries.map((a, i) => (
          <Entity
            id={`ai-anom:${a.norad_id}:${i}`}
            key={`ai-anom:${a.norad_id}:${i}`}
            position={Cartesian3.fromDegrees(
              a.pos.longitude, a.pos.latitude, a.pos.altitude_m || 0,
            )}
          >
            <PointGraphics
              pixelSize={26}
              color={Color.TRANSPARENT}
              outlineColor={Color.fromCssColorString('#a78bfa').withAlpha(0.85)}
              outlineWidth={2}
            />
          </Entity>
        ))}

        {/* Historical orbit trails */}
        {trailsOn && filtered.map((e) => {
          const key = satKey(e);
          const trail = trails.get(key);
          if (!trail || trail.length < 2) return null;
          const cat = classifySatellite(e.payload?.name);
          const color = Color.fromCssColorString(cat.color).withAlpha(0.55);
          return (
            <Entity id={`trail:${key}`} key={`trail:${key}`}>
              <PolylineGraphics
                positions={Cartesian3.fromDegreesArrayHeights(
                  trail.flatMap(([lon, lat, alt]) => [lon, lat, alt]),
                )}
                width={1.6}
                material={color}
                clampToGround={false}
              />
            </Entity>
          );
        })}

        {/* Predicted-trajectory polyline + tick points for the selected sat */}
        {aiForecastPath && (
          <>
            <Entity id={`ai-forecast-line:${aiForecastPath.norad_id}`}>
              <PolylineGraphics
                positions={Cartesian3.fromDegreesArrayHeights(
                  aiForecastPath.path.flatMap((p) => [p.lon, p.lat, (p.alt_km || 0) * 1000]),
                )}
                width={2.2}
                material={Color.fromCssColorString('#22d3ee').withAlpha(0.85)}
                clampToGround={false}
              />
            </Entity>
            {aiForecastPath.path.map((p, i) => (
              <Entity
                id={`ai-fc-pt:${aiForecastPath.norad_id}:${i}`}
                key={`ai-fc-pt:${aiForecastPath.norad_id}:${i}`}
                position={Cartesian3.fromDegrees(p.lon, p.lat, (p.alt_km || 0) * 1000)}
              >
                <PointGraphics
                  pixelSize={4}
                  color={Color.fromCssColorString('#22d3ee').withAlpha(0.95)}
                  outlineColor={Color.fromCssColorString('#03060f')}
                  outlineWidth={1}
                />
              </Entity>
            ))}
          </>
        )}

        {/* Live (current) conjunction proximity */}
        {conjunctions.map((c, i) => {
          const a = c.a.position, b = c.b.position;
          return (
            <Entity id={`conj:${i}`} key={`conj:${i}`}>
              <PolylineGraphics
                positions={Cartesian3.fromDegreesArrayHeights([
                  a.longitude, a.latitude, a.altitude_m || 0,
                  b.longitude, b.latitude, b.altitude_m || 0,
                ])}
                width={2}
                material={Color.fromCssColorString('#f87171').withAlpha(0.65)}
              />
            </Entity>
          );
        })}

        {/* Predicted (ML) conjunction-risk lines — risk-coloured, on top */}
        {aiConjunctions.map((c, i) => (
          <Entity id={`ai-conj:${i}`} key={`ai-conj:${i}`}>
            <PolylineGraphics
              positions={Cartesian3.fromDegreesArrayHeights([
                c.aPos.longitude, c.aPos.latitude, c.aPos.altitude_m || 0,
                c.bPos.longitude, c.bPos.latitude, c.bPos.altitude_m || 0,
              ])}
              width={2.4 + (c.risk || 0) * 1.5}
              material={riskColor(c.severity, 0.85)}
            />
          </Entity>
        ))}
      </Viewer>

      {/* Left sidebar — bounded vertical column: filters (fixed) + tracks (fill). */}
      <div className="sidebar-col sidebar-col-left">
        <GlassPanel title="Space · Filters" className="fixed">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div>
              <div className="label muted" style={{ fontSize: 10, letterSpacing: 1.2, marginBottom: 6 }}>
                CATEGORY
              </div>
              <div className="chip-row">
                {SATELLITE_CATEGORIES.map((c) => (
                  <span
                    key={c.id}
                    className={`chip ${category === c.id ? 'active' : ''}`}
                    onClick={() => setCategory(c.id)}
                    style={category === c.id ? { background: `linear-gradient(180deg, ${c.color}, ${c.color}cc)`, color: '#040818' } : undefined}
                  >
                    <span className="swatch" style={{ background: c.color }} />
                    {c.label}
                  </span>
                ))}
              </div>
            </div>

            <div className="toggle-list">
              <label className="toggle-row">
                <input type="checkbox" checked={trailsOn} onChange={(e) => setTrailsOn(e.target.checked)} />
                <span>Orbit trails</span>
              </label>
              <label className="toggle-row">
                <input
                  type="checkbox"
                  checked={layers.conjunctions}
                  onChange={(e) => onLayerChange('conjunctions', e.target.checked)}
                />
                <span>Live proximity ≤ {CONJUNCTION_KM} km</span>
                <span className="count">{conjunctions.length}</span>
              </label>
            </div>

            <div>
              <div className="label muted" style={{ fontSize: 10, letterSpacing: 1.2, marginBottom: 6 }}>
                PREDICTIVE INTELLIGENCE
              </div>
              <div className="toggle-list">
                <label className="toggle-row">
                  <input type="checkbox" checked={aiForecast} onChange={(e) => setAiForecast(e.target.checked)} />
                  <span>Forecast trajectory</span>
                  <span className={`live ${aiForecastPath ? 'on' : ''}`} />
                </label>
                <label className="toggle-row">
                  <input type="checkbox" checked={aiDensity} onChange={(e) => setAiDensity(e.target.checked)} />
                  <span>Predicted density</span>
                  <span className="count">{aiDensityCells.length}</span>
                </label>
                <label className="toggle-row">
                  <input type="checkbox" checked={aiConjOn} onChange={(e) => setAiConjOn(e.target.checked)} />
                  <span>AI conjunction risk</span>
                  <span className="count">{aiConjunctions.length}</span>
                </label>
                <label className="toggle-row">
                  <input type="checkbox" checked={aiAnomalyOn} onChange={(e) => setAiAnomalyOn(e.target.checked)} />
                  <span>Orbital anomalies</span>
                  <span className="count">{aiAnomalyEntries.length}</span>
                </label>
              </div>
            </div>
          </div>
        </GlassPanel>

        {/* Tracks list — `fill` consumes remaining vertical space inside the
            bounded left sidebar column, so it can never extend into the
            globe canvas or the bottom status bar. */}
        <GlassPanel title={`Tracks · ${filtered.length}`} className="fill">
          <ul className="entity-list">
            {filtered.slice(0, 60).map((e) => {
              const k = satKey(e);
              const cat = classifySatellite(e.payload?.name);
              return (
                <li
                  key={k}
                  className={selectedId === k ? 'selected' : ''}
                  onClick={() => setSelectedId(k)}
                >
                  <span className="swatch" style={{ background: cat.color, width: 8, height: 8, borderRadius: '50%' }} />
                  <span className="label">{e.payload?.name}</span>
                  <span className="sub">{e.payload?.altitude_km?.toFixed?.(0)} km</span>
                </li>
              );
            })}
            {filtered.length === 0 && <li className="dim">no tracks</li>}
          </ul>
        </GlassPanel>
      </div>

      {/* Right sidebar — bounded vertical column: awareness (fixed) + AI Risk (fill). */}
      <div className="sidebar-col sidebar-col-right">
        <GlassPanel title={selected ? 'Track · Detail' : 'Space · Awareness'} className="fixed">
          {!selected && (
            <div className="metric-grid">
              <MetricCard label="Tracks" value={filtered.length} accent="var(--sat)" />
              <MetricCard label="Categories" value={new Set(filtered.map((e) => classifySatellite(e.payload?.name).id)).size} />
              <MetricCard
                label="AI conjunctions"
                value={prediction?.counts?.conjunctions ?? '—'}
                accent="var(--danger)"
                sub={prediction?.model?.conjunction || (predLoading ? 'warming up' : 'no model')}
              />
              <MetricCard
                label="Anomalies"
                value={prediction?.counts?.anomalies ?? '—'}
                accent="#a78bfa"
                sub={prediction?.model?.anomaly}
              />
              <MetricCard
                label="Forecast horizon"
                value={prediction?.horizon_minutes ? `${prediction.horizon_minutes} min` : '—'}
                sub={prediction?.model?.forecaster}
              />
              <MetricCard
                label="Density peak"
                value={prediction?.density
                  ? `${prediction.density.peak_current} → ${prediction.density.peak_predicted}`
                  : '—'}
                sub={prediction?.model?.density}
              />
            </div>
          )}
          {selected && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div style={{ fontWeight: 600, fontSize: 14 }}>{selected.payload?.name}</div>
              <div className="metric-grid">
                <MetricCard label="NORAD" value={selected.payload?.norad_id} />
                <MetricCard label="Category" value={classifySatellite(selected.payload?.name).label} />
                <MetricCard label="Altitude" value={`${selected.payload?.altitude_km?.toFixed?.(1)} km`} />
                <MetricCard label="Velocity" value={`${selected.payload?.velocity_kms?.toFixed?.(2)} km/s`} />
                <MetricCard
                  label="Inclination"
                  value={`${inclination(selected.payload?.tle?.line2)?.toFixed?.(2) ?? '—'}°`}
                />
                <MetricCard
                  label="Forecast"
                  value={aiForecastPath ? `${aiForecastPath.path.length} pts` : '—'}
                  sub={aiForecastPath ? `+${aiForecastPath.path[aiForecastPath.path.length - 1].t_offset_min} min` : 'no forecast'}
                  accent="var(--accent)"
                />
              </div>
              <button
                className="chip"
                onClick={() => setSelectedId(null)}
                style={{ alignSelf: 'flex-start' }}
              >
                Clear selection
              </button>
            </div>
          )}
        </GlassPanel>

        {/* AI Risk panel — `fill` inside the right sidebar column.
            Inherits the column's bounded height; its body scrolls
            internally when conjunction/anomaly lists grow. */}
        <GlassPanel
          className="fill ai-risk"
          title="AI Risk · Predictive intelligence"
          right={
            <span className={`live ${prediction ? 'on' : ''}`} title={predError || ''} />
          }
        >
          {!prediction && (
            <div className="dim" style={{ fontSize: 11 }}>
              {predError
                ? `prediction service unavailable: ${predError}`
                : 'ML service warming up — first prediction in ~20 s.'}
            </div>
          )}
          {prediction && (
            <div className="ai-risk-sections">
              <div className="dim mono" style={{ fontSize: 10 }}>
                forecaster: <b>{prediction.model?.forecaster}</b> · density:{' '}
                <b>{prediction.model?.density}</b> · anomaly:{' '}
                <b>{prediction.model?.anomaly}</b>
              </div>
              {riskModel?.status === 'trained' && (
                <div className="dim mono" style={{ fontSize: 10 }}>
                  spark-risk: <b style={{ color: 'var(--accent-2)' }}>{riskModel.model_kind}</b>
                  {' '}· R²{' '}
                  <b style={{
                    color: (riskModel.metrics?.r2 ?? 0) >= 0.7 ? 'var(--ok)' : 'var(--warn)',
                  }}>
                    {Number(riskModel.metrics?.r2 ?? 0).toFixed(2)}
                  </b>
                  {' '}· top{' '}
                  <b style={{ color: 'var(--accent)' }}>
                    {riskModel.top_features?.[0]?.name || '—'}
                  </b>
                </div>
              )}

              <div>
                <div className="label muted" style={{ fontSize: 10, letterSpacing: 1.2, marginBottom: 4 }}>
                  CONJUNCTION RISK · {prediction.counts?.conjunctions ?? 0}
                </div>
                <ul className="entity-list ai-risk-list">
                  {(prediction.conjunctions || []).slice(0, 6).map((c, i) => (
                    <li key={i}>
                      <span
                        className="swatch"
                        style={{
                          background: { high: '#f43f5e', medium: '#fb923c', low: '#fbbf24' }[c.severity] || '#fbbf24',
                          width: 8, height: 8, borderRadius: '50%',
                        }}
                      />
                      <span className="label">
                        {c.a.name} ↔ {c.b.name}
                      </span>
                      <span className="sub">
                        {c.min_distance_km} km · {c.tca_minutes} min · risk {c.risk}
                      </span>
                    </li>
                  ))}
                  {(prediction.conjunctions || []).length === 0 && (
                    <li className="dim">no conjunctions within threshold</li>
                  )}
                </ul>
              </div>

              <div>
                <div className="label muted" style={{ fontSize: 10, letterSpacing: 1.2, marginBottom: 4 }}>
                  ORBITAL ANOMALIES · {prediction.counts?.anomalies ?? 0}
                </div>
                <ul className="entity-list ai-risk-list">
                  {(prediction.anomalies || []).slice(0, 6).map((a, i) => (
                    <li
                      key={i}
                      className={String(a.norad_id) === selectedId ? 'selected' : ''}
                      onClick={() => setSelectedId(String(a.norad_id))}
                    >
                      <span
                        className="swatch"
                        style={{
                          background: a.severity === 'high' ? '#a78bfa' : '#c084fc',
                          width: 8, height: 8, borderRadius: '50%',
                        }}
                      />
                      <span className="label">{a.name}</span>
                      <span className="sub">score {a.score}</span>
                    </li>
                  ))}
                  {(prediction.anomalies || []).length === 0 && (
                    <li className="dim">no anomalies flagged</li>
                  )}
                </ul>
              </div>
            </div>
          )}
        </GlassPanel>
      </div>
    </div>
  );
}
