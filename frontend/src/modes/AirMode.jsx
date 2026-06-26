import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Map as MapGL, Source, Layer, NavigationControl } from 'react-map-gl/maplibre';
import 'maplibre-gl/dist/maplibre-gl.css';

import GlassPanel from '../components/GlassPanel.jsx';
import MetricCard from '../components/MetricCard.jsx';
import { usePredictions } from '../hooks/usePredictions.js';
import { useRiskModel } from '../hooks/useAnalytics.js';
import {
  registerAircraftIcons,
  makeAircraftIcon,
  PLANE_ICONS,
  ICON_IMAGE_EXPRESSION,
} from '../utils/aircraftIcon.js';

const MAP_STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';
const EMPTY_FC = { type: 'FeatureCollection', features: [] };

// Zoom at which the view transitions from clusters/dots to live aircraft icons.
const ICON_ZOOM = 5;
// Beyond this telemetry age, a track is too stale to dead-reckon — we pin it
// to its last known fix rather than extrapolating an increasingly wrong path.
const STALE_AFTER_S = 180;
// Imperative source refresh cadence.
const AIRCRAFT_FPS = 24;
const TRAIL_REFRESH_MS = 1500;

function acKey(env) {
  return String(env?.payload?.icao24 ?? env?.event_id);
}

const ALT_RAMP = [
  0,     '#38bdf8',
  3000,  '#34d399',
  8000,  '#fbbf24',
  12000, '#fb923c',
  16000, '#f87171',
];

/** Dead-reckon a track's position forward from its last known fix. */
function extrapolate(entry, nowMs) {
  const age = (nowMs - entry.t) / 1000;
  // No motion to extrapolate, or telemetry too stale to trust — show last fix.
  if (entry.onGround || !entry.velocity || age <= 0 || age > STALE_AFTER_S) {
    return [entry.lon, entry.lat];
  }
  const dist = entry.velocity * age; // metres
  const hdg = ((entry.heading || 0) * Math.PI) / 180;
  const dLat = (dist * Math.cos(hdg)) / 111320;
  const dLon = (dist * Math.sin(hdg)) / (111320 * Math.cos((entry.lat * Math.PI) / 180));
  return [entry.lon + dLon, entry.lat + dLat];
}

// ---- Layer definitions -----------------------------------------------------

const clusterLayer = {
  id: 'aircraft-clusters',
  type: 'circle',
  source: 'aircraft',
  filter: ['has', 'point_count'],
  paint: {
    'circle-color': '#22d3ee',
    'circle-opacity': 0.16,
    'circle-stroke-color': '#22d3ee',
    'circle-stroke-width': 1,
    'circle-radius': ['step', ['get', 'point_count'], 16, 25, 22, 75, 30, 150, 38],
  },
};

const clusterCountLayer = {
  id: 'aircraft-cluster-count',
  type: 'symbol',
  source: 'aircraft',
  filter: ['has', 'point_count'],
  layout: {
    'text-field': '{point_count_abbreviated}',
    'text-size': 11,
    'text-font': ['Open Sans Semibold', 'Arial Unicode MS Regular'],
  },
  paint: { 'text-color': '#e6ecff' },
};

// Sparse unclustered points while zoomed out — small dots.
const dotsLayer = {
  id: 'aircraft-dots',
  type: 'circle',
  source: 'aircraft',
  filter: ['!', ['has', 'point_count']],
  maxzoom: ICON_ZOOM,
  paint: {
    'circle-radius': ['interpolate', ['linear'], ['zoom'], 1, 1.6, ICON_ZOOM, 3.4],
    'circle-color': ['interpolate', ['linear'], ['coalesce', ['get', 'altitude_m'], 0], ...ALT_RAMP],
    'circle-opacity': 0.9,
  },
};

// Live rotated aircraft icons once zoomed in. Uses pre-coloured raster
// icons selected by altitude band — no SDF, so rendering is GPU-portable.
const iconLayer = {
  id: 'aircraft-icons',
  type: 'symbol',
  source: 'aircraft',
  filter: ['!', ['has', 'point_count']],
  minzoom: ICON_ZOOM,
  layout: {
    'icon-image': ICON_IMAGE_EXPRESSION,
    'icon-size': ['interpolate', ['linear'], ['zoom'], ICON_ZOOM, 0.55, 9, 0.85, 13, 1.15],
    'icon-rotate': ['coalesce', ['get', 'heading_deg'], 0],
    'icon-rotation-alignment': 'map',
    'icon-allow-overlap': true,
    'icon-ignore-placement': true,
  },
  paint: {
    'icon-opacity': [
      'case',
      ['get', 'stale'], 0.4,
      ['get', 'on_ground'], 0.5,
      1,
    ],
  },
};

// Highlight ring for the selected aircraft (filter supplied at render time).
const SELECTED_PAINT = {
  'circle-radius': ['interpolate', ['linear'], ['zoom'], ICON_ZOOM, 13, 12, 28],
  'circle-color': 'rgba(34,211,238,0.12)',
  'circle-stroke-color': '#22d3ee',
  'circle-stroke-width': 1.6,
};

const labelLayer = {
  id: 'aircraft-labels',
  type: 'symbol',
  source: 'aircraft',
  filter: ['!', ['has', 'point_count']],
  minzoom: 6.5,
  layout: {
    'text-field': ['coalesce', ['get', 'callsign'], ['get', 'icao24']],
    'text-size': 10,
    'text-offset': [0, 1.3],
    'text-anchor': 'top',
    'text-font': ['Open Sans Regular', 'Arial Unicode MS Regular'],
    'text-optional': true,
  },
  paint: {
    'text-color': '#aab7dd',
    'text-halo-color': '#03060f',
    'text-halo-width': 1.3,
  },
};

const trailsLayer = {
  id: 'aircraft-trails',
  type: 'line',
  source: 'trails',
  minzoom: ICON_ZOOM - 0.5,
  layout: { 'line-cap': 'round', 'line-join': 'round' },
  paint: {
    'line-color': ['interpolate', ['linear'], ['coalesce', ['get', 'altitude_m'], 0], ...ALT_RAMP],
    'line-width': ['interpolate', ['linear'], ['zoom'], ICON_ZOOM, 1, 11, 2.2],
    'line-opacity': 0.55,
  },
};

// --- Predictive-intelligence layers (fed by /api/v1/predictions/aircraft) ---

const aiDensityHeatmapLayer = {
  id: 'air-ai-density',
  type: 'heatmap',
  source: 'air-ai-density',
  maxzoom: ICON_ZOOM + 0.5,
  paint: {
    'heatmap-weight': [
      'interpolate', ['linear'], ['coalesce', ['get', 'predicted'], 0],
      0, 0, 10, 1,
    ],
    'heatmap-intensity': ['interpolate', ['linear'], ['zoom'], 0, 0.6, ICON_ZOOM, 2.0],
    'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 0, 30, 4, 60, ICON_ZOOM, 80],
    'heatmap-color': [
      'interpolate', ['linear'], ['heatmap-density'],
      0,   'rgba(0,0,0,0)',
      0.2, 'rgba(34,211,238,0.45)',
      0.5, 'rgba(251,191,36,0.65)',
      0.8, 'rgba(251,113,36,0.78)',
      1,   'rgba(244,63,94,0.85)',
    ],
    'heatmap-opacity': 0.7,
  },
};

const aiForecastLineLayer = {
  id: 'air-ai-forecast',
  type: 'line',
  source: 'air-ai-forecast',
  layout: { 'line-cap': 'round', 'line-join': 'round' },
  paint: {
    'line-color': '#22d3ee',
    'line-width': ['interpolate', ['linear'], ['zoom'], 4, 1.4, 10, 2.6],
    'line-opacity': 0.9,
    'line-dasharray': [2, 2.5],
  },
};

const aiForecastPointLayer = {
  id: 'air-ai-forecast-pts',
  type: 'circle',
  source: 'air-ai-forecast',
  filter: ['==', ['geometry-type'], 'Point'],
  paint: {
    'circle-radius': 2.4,
    'circle-color': '#22d3ee',
    'circle-stroke-color': '#03060f',
    'circle-stroke-width': 1,
  },
};

const aiAnomalyLayer = {
  id: 'air-ai-anomalies',
  type: 'circle',
  source: 'air-ai-anomalies',
  paint: {
    'circle-radius': ['interpolate', ['linear'], ['zoom'], 3, 6, 8, 14],
    'circle-color': 'rgba(167,139,250,0.10)',
    'circle-stroke-color': '#a78bfa',
    'circle-stroke-width': 1.8,
    'circle-opacity': 0.95,
  },
};

// ---------------------------------------------------------------------------

export default function AirMode({ entities, search, layers, onLayerChange }) {
  const mapRef = useRef(null);
  const [mapReady, setMapReady] = useState(false);
  const [selectedKey, setSelectedKey] = useState(null);
  const [zoom, setZoom] = useState(1.6);

  // Authoritative per-aircraft state, updated from WebSocket snapshots.
  // Map<key, {lon,lat,heading,velocity,alt,onGround,t,payload,trail:[[lon,lat],...]}>
  const truthRef = useRef(new Map());
  const trailsDirtyRef = useRef(true);

  // Predictive-intelligence toggles (local — these only matter in Air mode).
  const [aiDensity, setAiDensity] = useState(true);
  const [aiForecast, setAiForecast] = useState(true);
  const [aiAnomalyOn, setAiAnomalyOn] = useState(true);

  const { prediction, error: predError, loading: predLoading } = usePredictions('aircraft', {
    intervalMs: 15000,
  });
  const riskModel = useRiskModel({ intervalMs: 60000 });

  const filtered = useMemo(() => {
    const q = (search || '').trim().toLowerCase();
    if (!q) return entities;
    return entities.filter((e) => {
      const p = e.payload || {};
      return (
        (p.callsign || '').toLowerCase().includes(q) ||
        (p.icao24 || '').toLowerCase().includes(q) ||
        (p.origin_country || '').toLowerCase().includes(q)
      );
    });
  }, [entities, search]);

  // Sync authoritative truth + trail history whenever telemetry changes.
  useEffect(() => {
    const truth = truthRef.current;
    const seen = new Set();
    const now = Date.now();

    for (const e of filtered) {
      const k = acKey(e);
      const pos = e.position;
      if (!pos) continue;
      seen.add(k);
      const prev = truth.get(k);
      const lon = pos.longitude;
      const lat = pos.latitude;
      const recordedT = Date.parse(e.recorded_at) || now;

      let trail = prev?.trail || [];
      const last = trail[trail.length - 1];
      if (!last || Math.abs(last[0] - lon) > 0.008 || Math.abs(last[1] - lat) > 0.008) {
        trail = trail.concat([[lon, lat]]);
        if (trail.length > 18) trail.shift();
        trailsDirtyRef.current = true;
      }

      truth.set(k, {
        lon,
        lat,
        heading: e.payload?.heading_deg ?? prev?.heading ?? 0,
        velocity: e.payload?.velocity_ms ?? 0,
        alt: pos.altitude_m ?? 0,
        onGround: !!e.payload?.on_ground,
        t: recordedT,
        payload: e.payload,
        trail,
      });
    }

    // Drop tracks that aged out of the snapshot.
    for (const k of truth.keys()) {
      if (!seen.has(k)) {
        truth.delete(k);
        trailsDirtyRef.current = true;
      }
    }
  }, [filtered]);

  // Register aircraft icons once the style is ready, and keep them registered
  // for the lifetime of the map: `styleimagemissing` fires if a layer ever
  // references an image that isn't present (e.g. after a style reload), so we
  // re-add it on demand. This makes the addImage lifecycle bulletproof.
  const onMapLoad = useCallback(() => {
    const map = mapRef.current?.getMap();
    if (!map) return;
    registerAircraftIcons(map);
    map.on('styleimagemissing', (e) => {
      const color = PLANE_ICONS[e.id];
      if (color && !map.hasImage(e.id)) {
        map.addImage(e.id, makeAircraftIcon(64, color), { pixelRatio: 2 });
      }
    });
    setMapReady(true);
  }, []);

  // Animation loop: dead-reckon every track and push to MapLibre imperatively.
  useEffect(() => {
    if (!mapReady) return undefined;
    const map = mapRef.current?.getMap();
    if (!map) return undefined;

    let raf = 0;
    let lastAircraft = 0;
    let lastTrails = 0;

    const tick = () => {
      const now = Date.now();

      if (now - lastAircraft >= 1000 / AIRCRAFT_FPS) {
        lastAircraft = now;
        const features = [];
        truthRef.current.forEach((entry, key) => {
          const [lon, lat] = extrapolate(entry, now);
          const stale = (now - entry.t) / 1000 > STALE_AFTER_S;
          features.push({
            type: 'Feature',
            id: key,
            properties: {
              key,
              callsign: (entry.payload?.callsign || entry.payload?.icao24 || '').trim(),
              icao24: entry.payload?.icao24,
              heading_deg: entry.heading,
              altitude_m: entry.alt,
              on_ground: entry.onGround,
              stale,
            },
            geometry: { type: 'Point', coordinates: [lon, lat] },
          });
        });
        const src = map.getSource('aircraft');
        if (src) src.setData({ type: 'FeatureCollection', features });
      }

      if (trailsDirtyRef.current && now - lastTrails >= TRAIL_REFRESH_MS) {
        lastTrails = now;
        trailsDirtyRef.current = false;
        const features = [];
        truthRef.current.forEach((entry) => {
          if (!entry.trail || entry.trail.length < 2) return;
          features.push({
            type: 'Feature',
            properties: { altitude_m: entry.alt },
            geometry: { type: 'LineString', coordinates: entry.trail },
          });
        });
        const src = map.getSource('trails');
        if (src) src.setData({ type: 'FeatureCollection', features });
      }

      raf = requestAnimationFrame(tick);
    };

    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [mapReady]);

  // Re-emit trail geometry when the layer is (re)enabled.
  useEffect(() => {
    if (layers.trails) trailsDirtyRef.current = true;
  }, [layers.trails]);

  const onMapClick = (event) => {
    const map = mapRef.current?.getMap();
    if (!map) return;
    const hits = map.queryRenderedFeatures(event.point, {
      layers: ['aircraft-icons', 'aircraft-dots', 'aircraft-clusters'],
    });
    const cluster = hits.find((f) => f.layer.id === 'aircraft-clusters');
    if (cluster) {
      const src = map.getSource('aircraft');
      src.getClusterExpansionZoom(cluster.properties.cluster_id).then((z) => {
        map.easeTo({ center: cluster.geometry.coordinates, zoom: z + 0.4, duration: 700 });
      });
      return;
    }
    const hit = hits.find((f) => f.layer.id === 'aircraft-icons' || f.layer.id === 'aircraft-dots');
    setSelectedKey(hit ? hit.properties.key : null);
  };

  // Ease toward a freshly selected aircraft.
  useEffect(() => {
    if (!selectedKey) return;
    const map = mapRef.current?.getMap();
    const entry = truthRef.current.get(selectedKey);
    if (!map || !entry) return;
    map.easeTo({
      center: [entry.lon, entry.lat],
      zoom: Math.max(map.getZoom(), ICON_ZOOM + 1.5),
      duration: 900,
    });
  }, [selectedKey]);

  const selected = useMemo(
    () => filtered.find((e) => acKey(e) === selectedKey),
    [filtered, selectedKey],
  );

  const stats = useMemo(() => {
    if (filtered.length === 0) return { avg: 0, max: 0, ground: 0 };
    let sum = 0, max = 0, ground = 0;
    for (const e of filtered) {
      const a = e.position?.altitude_m || 0;
      if (a > max) max = a;
      sum += a;
      if (e.payload?.on_ground) ground += 1;
    }
    return { avg: sum / filtered.length, max, ground };
  }, [filtered]);

  const trackingActive = zoom >= ICON_ZOOM;

  // --- Prediction-derived GeoJSON ---------------------------------------
  const aiDensityGeoJson = useMemo(() => {
    if (!aiDensity || !prediction?.density?.cells) return EMPTY_FC;
    const features = [];
    for (const c of prediction.density.cells) {
      if (!(c.predicted > 0)) continue;
      features.push({
        type: 'Feature',
        properties: { predicted: c.predicted, current: c.count },
        geometry: { type: 'Point', coordinates: [c.lon, c.lat] },
      });
    }
    return { type: 'FeatureCollection', features };
  }, [prediction, aiDensity]);

  const aiForecastGeoJson = useMemo(() => {
    if (!aiForecast || !selectedKey || !prediction?.forecasts) return EMPTY_FC;
    const f = prediction.forecasts.find(
      (x) => String(x.icao24).toLowerCase() === String(selectedKey).toLowerCase(),
    );
    if (!f || !f.path || f.path.length < 2) return EMPTY_FC;
    const coords = f.path.map((p) => [p.lon, p.lat]);
    return {
      type: 'FeatureCollection',
      features: [
        {
          type: 'Feature',
          properties: { kind: 'line' },
          geometry: { type: 'LineString', coordinates: coords },
        },
        ...f.path.map((p) => ({
          type: 'Feature',
          properties: { t: p.t_offset_min },
          geometry: { type: 'Point', coordinates: [p.lon, p.lat] },
        })),
      ],
    };
  }, [prediction, aiForecast, selectedKey]);

  const aiAnomalyGeoJson = useMemo(() => {
    if (!aiAnomalyOn || !prediction?.anomalies) return EMPTY_FC;
    const features = [];
    for (const a of prediction.anomalies) {
      const entry = truthRef.current.get(String(a.icao24));
      if (!entry) continue;
      features.push({
        type: 'Feature',
        properties: { icao24: a.icao24, score: a.score, severity: a.severity },
        geometry: { type: 'Point', coordinates: [entry.lon, entry.lat] },
      });
    }
    return { type: 'FeatureCollection', features };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [prediction, aiAnomalyOn]);

  const selectedForecast = useMemo(() => {
    if (!selectedKey || !prediction?.forecasts) return null;
    return prediction.forecasts.find(
      (x) => String(x.icao24).toLowerCase() === String(selectedKey).toLowerCase(),
    ) || null;
  }, [prediction, selectedKey]);

  return (
    <div className="mode-fade" style={{ position: 'absolute', inset: 0 }}>
      <MapGL
        ref={mapRef}
        mapStyle={MAP_STYLE}
        initialViewState={{ longitude: 5, latitude: 25, zoom: 1.7 }}
        onLoad={onMapLoad}
        onZoom={(e) => {
          const z = e.target.getZoom();
          setZoom((prev) => (Math.abs(prev - z) >= 0.25 ? z : prev));
        }}
        onClick={onMapClick}
        attributionControl={{ compact: true }}
        style={{ position: 'absolute', inset: 0 }}
        interactiveLayerIds={['aircraft-icons', 'aircraft-dots', 'aircraft-clusters']}
      >
        <NavigationControl position="bottom-right" showCompass={false} />

        {layers.trails && (
          <Source id="trails" type="geojson" data={EMPTY_FC}>
            <Layer {...trailsLayer} />
          </Source>
        )}

        {/* Predicted airspace-density heatmap (below aircraft) */}
        {aiDensity && (
          <Source id="air-ai-density" type="geojson" data={aiDensityGeoJson}>
            <Layer {...aiDensityHeatmapLayer} />
          </Source>
        )}

        {/* Forecast trajectory for the selected aircraft */}
        {aiForecast && selectedKey && (
          <Source id="air-ai-forecast" type="geojson" data={aiForecastGeoJson}>
            <Layer {...aiForecastLineLayer} />
            <Layer {...aiForecastPointLayer} />
          </Source>
        )}

        {/* Anomaly halos (above aircraft icons) */}
        {aiAnomalyOn && (
          <Source id="air-ai-anomalies" type="geojson" data={aiAnomalyGeoJson}>
            <Layer {...aiAnomalyLayer} />
          </Source>
        )}

        <Source
          id="aircraft"
          type="geojson"
          data={EMPTY_FC}
          cluster={layers.clustering}
          clusterRadius={42}
          clusterMaxZoom={ICON_ZOOM}
        >
          <Layer {...clusterLayer} />
          <Layer {...clusterCountLayer} />
          <Layer {...dotsLayer} />
          <Layer
            id="aircraft-selected"
            type="circle"
            source="aircraft"
            filter={['==', ['get', 'key'], selectedKey || '__none__']}
            paint={SELECTED_PAINT}
          />
          <Layer {...iconLayer} />
          {layers.labels && <Layer {...labelLayer} />}
        </Source>
      </MapGL>

      {/* Left sidebar — bounded vertical column. Controls (fixed) +
          optional Matches (fill) when a search is active. */}
      <div className="sidebar-col sidebar-col-left">
        <GlassPanel title="Air · Controls" className="fixed">
          <div className="toggle-list" style={{ marginBottom: 12 }}>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={layers.clustering}
                onChange={(e) => onLayerChange('clustering', e.target.checked)}
              />
              <span>Cluster dense airspace</span>
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={layers.trails}
                onChange={(e) => onLayerChange('trails', e.target.checked)}
              />
              <span>Movement trails</span>
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={layers.labels}
                onChange={(e) => onLayerChange('labels', e.target.checked)}
              />
              <span>Callsign labels</span>
            </label>
          </div>

          <div
            className="toggle-row"
            style={{
              marginBottom: 12,
              borderColor: trackingActive ? 'var(--ac)' : 'var(--border)',
            }}
          >
            <span className={`live ${trackingActive ? 'on' : ''}`} />
            <span>{trackingActive ? 'Live tracking' : 'Cluster overview'}</span>
            <span className="count">z{zoom.toFixed(1)}</span>
          </div>
          <div className="dim" style={{ fontSize: 10, marginBottom: 12, lineHeight: 1.5 }}>
            Zoom in past z{ICON_ZOOM} for individual heading-rotated aircraft icons
            with live dead-reckoned movement; zoom out for congestion clusters.
          </div>

          <div className="label muted" style={{ fontSize: 10, letterSpacing: 1.2, marginBottom: 6 }}>
            ALTITUDE
          </div>
          <div
            style={{
              height: 8,
              borderRadius: 4,
              background: `linear-gradient(90deg, ${ALT_RAMP.filter((_, i) => i % 2 === 1).join(',')})`,
              marginBottom: 12,
            }}
          />
          <div className="dim" style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, marginBottom: 12 }}>
            <span>0 m</span><span>3 km</span><span>8 km</span><span>12 km</span><span>16 km+</span>
          </div>

          {/* Predictive intelligence toggles */}
          <div className="label muted" style={{ fontSize: 10, letterSpacing: 1.2, marginBottom: 6 }}>
            PREDICTIVE INTELLIGENCE
          </div>
          <div className="toggle-list">
            <label className="toggle-row">
              <input type="checkbox" checked={aiDensity} onChange={(e) => setAiDensity(e.target.checked)} />
              <span>Predicted congestion</span>
              <span className="count">{aiDensityGeoJson.features.length}</span>
            </label>
            <label className="toggle-row">
              <input type="checkbox" checked={aiForecast} onChange={(e) => setAiForecast(e.target.checked)} />
              <span>Forecast trajectory</span>
              <span className={`live ${selectedForecast ? 'on' : ''}`} />
            </label>
            <label className="toggle-row">
              <input type="checkbox" checked={aiAnomalyOn} onChange={(e) => setAiAnomalyOn(e.target.checked)} />
              <span>Movement anomalies</span>
              <span className="count">{aiAnomalyGeoJson.features.length}</span>
            </label>
          </div>
        </GlassPanel>

        {/* Optional Matches list — `fill` fills remaining left-column
            space when a search is active. */}
        {search && (
          <GlassPanel title={`Matches · ${filtered.length}`} className="fill">
            <ul className="entity-list">
              {filtered.slice(0, 100).map((e) => {
                const k = acKey(e);
                return (
                  <li
                    key={k}
                    className={selectedKey === k ? 'selected' : ''}
                    onClick={() => setSelectedKey(k)}
                  >
                    <span className="label">
                      {(e.payload?.callsign || e.payload?.icao24 || '').trim()}
                    </span>
                    <span className="sub">{e.payload?.origin_country}</span>
                  </li>
                );
              })}
              {filtered.length === 0 && <li className="dim">no matches</li>}
            </ul>
          </GlassPanel>
        )}
      </div>

      {/* Right sidebar — bounded vertical column: track detail / fleet
          (fixed) + AI Risk (fill). */}
      <div className="sidebar-col sidebar-col-right">
        <GlassPanel className="fixed" title={selected ? 'Track · Detail' : 'Air · Fleet'}>
          {!selected && (
            <div className="metric-grid">
              <MetricCard label="Tracks" value={filtered.length} accent="var(--ac)" />
              <MetricCard
                label="Airborne"
                value={filtered.length - stats.ground}
                sub={`${stats.ground} on ground`}
              />
              <MetricCard label="Avg altitude" value={`${(stats.avg / 1000).toFixed(1)} km`} />
              <MetricCard label="Peak altitude" value={`${(stats.max / 1000).toFixed(1)} km`} />
              <MetricCard
                label="AI forecasts"
                value={prediction?.counts?.forecasts ?? '—'}
                accent="var(--accent)"
                sub={prediction?.model?.forecaster || (predLoading ? 'warming up' : '—')}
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
                sub="dead-reckoned"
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
              <div style={{ fontWeight: 600, fontSize: 14 }}>
                {(selected.payload?.callsign || selected.payload?.icao24 || '').trim()}
                <span className="dim" style={{ marginLeft: 8, fontWeight: 400 }}>
                  {selected.payload?.icao24}
                </span>
              </div>
              <div className="metric-grid">
                <MetricCard label="Origin" value={selected.payload?.origin_country || '—'} />
                <MetricCard
                  label="Altitude"
                  value={`${((selected.position?.altitude_m || 0) / 1000).toFixed(2)} km`}
                />
                <MetricCard label="Speed" value={`${(selected.payload?.velocity_ms ?? 0).toFixed(0)} m/s`} />
                <MetricCard label="Heading" value={`${(selected.payload?.heading_deg ?? 0).toFixed(0)}°`} />
                <MetricCard
                  label="Coords"
                  value={`${selected.position.latitude.toFixed(2)}, ${selected.position.longitude.toFixed(2)}`}
                />
                <MetricCard
                  label="Status"
                  value={selected.payload?.on_ground ? 'GROUND' : 'AIRBORNE'}
                  accent={selected.payload?.on_ground ? 'var(--warn)' : 'var(--ac)'}
                />
                <MetricCard
                  label="Forecast"
                  value={selectedForecast ? `${selectedForecast.path.length} pts` : '—'}
                  sub={
                    selectedForecast
                      ? `+${selectedForecast.path[selectedForecast.path.length - 1].t_offset_min} min`
                      : (prediction?.model?.forecaster || 'no forecast')
                  }
                  accent="var(--accent)"
                />
              </div>
              <div className="dim" style={{ fontSize: 10 }}>
                Updated {new Date(selected.recorded_at).toUTCString().split(' ').slice(4, 5)[0]} UTC ·
                position dead-reckoned between fixes
              </div>
              <button
                className="chip"
                onClick={() => setSelectedKey(null)}
                style={{ alignSelf: 'flex-start' }}
              >
                Clear selection
              </button>
            </div>
          )}
        </GlassPanel>

        {/* AI Risk panel — `fill` inside the right sidebar column. */}
        <GlassPanel
          className="fill ai-risk"
          title="AI Risk · Aircraft intelligence"
          right={<span className={`live ${prediction ? 'on' : ''}`} title={predError || ''} />}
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
                  MOVEMENT ANOMALIES · {prediction.counts?.anomalies ?? 0}
                </div>
                <ul className="entity-list ai-risk-list">
                  {(prediction.anomalies || []).slice(0, 6).map((a, i) => (
                    <li
                      key={`${a.icao24}-${i}`}
                      className={String(a.icao24) === selectedKey ? 'selected' : ''}
                      onClick={() => setSelectedKey(String(a.icao24))}
                    >
                      <span
                        className="swatch"
                        style={{
                          background: a.severity === 'high' ? '#a78bfa' : '#c084fc',
                          width: 8, height: 8, borderRadius: '50%',
                        }}
                      />
                      <span className="label">{a.name || a.icao24}</span>
                      <span className="sub">score {a.score}</span>
                    </li>
                  ))}
                  {(prediction.anomalies || []).length === 0 && (
                    <li className="dim">no anomalies flagged</li>
                  )}
                </ul>
              </div>

              <div className="metric-grid" style={{ gap: 6 }}>
                <MetricCard
                  label="Tracks"
                  value={prediction.counts?.aircraft ?? 0}
                  sub={`${prediction.counts?.on_ground ?? 0} on ground`}
                />
                <MetricCard
                  label="Density peak"
                  value={`${prediction.density?.peak_current ?? 0} → ${prediction.density?.peak_predicted ?? 0}`}
                  sub={`+${prediction.horizon_minutes ?? 0} min`}
                  accent="var(--ac)"
                />
              </div>
            </div>
          )}
        </GlassPanel>
      </div>
    </div>
  );
}
