import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Map as MapGL, Source, Layer, NavigationControl } from 'react-map-gl/maplibre';
import 'maplibre-gl/dist/maplibre-gl.css';

import GlassPanel from '../components/GlassPanel.jsx';
import MetricCard from '../components/MetricCard.jsx';
import { temperatureColor } from '../utils/colors.js';
import {
  fetchRainviewerFrames,
  radarTileUrl,
  cloudTileUrl,
  frameLabel,
} from '../utils/rainviewer.js';

const MAP_STYLE = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';
const EMPTY_FC = { type: 'FeatureCollection', features: [] };

// Wind-field particle engine tuning.
const WIND_PARTICLES = 280;
const WIND_FPS = 22;
const WIND_GAIN = 0.05;        // deg per (m/s) per second — visually time-compressed
const WIND_MAX_AGE = 110;      // frames before respawn
const WIND_TRAIL = 6;          // points kept per particle path

// Frame animation cadence (slow stepping — interval, not rAF).
const FRAME_MS = 700;

const TEMP_RAMP = [
  -30, '#94c5ff',
  0,   '#38bdf8',
  15,  '#86efac',
  25,  '#fbbf24',
  35,  '#f87171',
];

// Stable paint objects so react-map-gl never re-applies (we drive opacity imperatively).
const RADAR_HIDDEN_PAINT = { 'raster-opacity': 0, 'raster-fade-duration': 0 };
const CLOUD_HIDDEN_PAINT = { 'raster-opacity': 0, 'raster-fade-duration': 0 };

const heatmapLayer = {
  id: 'wx-heatmap',
  type: 'heatmap',
  source: 'wx-heat',
  maxzoom: 9,
  paint: {
    'heatmap-weight': [
      'interpolate', ['linear'], ['coalesce', ['get', 'temperature_c'], 10],
      -25, 0.15, 40, 1,
    ],
    'heatmap-intensity': ['interpolate', ['linear'], ['zoom'], 0, 0.7, 9, 2.4],
    'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 0, 45, 4, 95, 9, 170],
    'heatmap-color': [
      'interpolate', ['linear'], ['heatmap-density'],
      0,    'rgba(0,0,0,0)',
      0.2,  'rgba(56,189,248,0.45)',
      0.45, 'rgba(134,239,172,0.55)',
      0.7,  'rgba(251,191,36,0.7)',
      1,    'rgba(248,113,113,0.85)',
    ],
    'heatmap-opacity': 0.7,
  },
};

const windFieldLayer = {
  id: 'wx-windfield',
  type: 'line',
  source: 'wx-wind',
  layout: { 'line-cap': 'round', 'line-join': 'round' },
  paint: {
    'line-color': [
      'interpolate', ['linear'], ['get', 'speed'],
      0, '#7dd3fc', 8, '#a3e635', 16, '#fbbf24', 26, '#fb7185',
    ],
    'line-width': ['interpolate', ['linear'], ['zoom'], 1, 0.7, 6, 1.8],
    'line-opacity': ['*', 0.8, ['get', 'fade']],
  },
};

const stationLayer = {
  id: 'wx-stations',
  type: 'circle',
  source: 'wx-pts',
  paint: {
    'circle-radius': ['interpolate', ['linear'], ['zoom'], 1, 9, 6, 16],
    'circle-color': [
      'interpolate', ['linear'], ['coalesce', ['get', 'temperature_c'], 0], ...TEMP_RAMP,
    ],
    'circle-opacity': 0.9,
    'circle-stroke-width': 1.5,
    'circle-stroke-color': '#ffffff',
  },
};

const stationLabelLayer = {
  id: 'wx-labels',
  type: 'symbol',
  source: 'wx-pts',
  layout: {
    'text-field': ['concat', ['to-string', ['round', ['get', 'temperature_c']]], '°C'],
    'text-size': 11,
    'text-offset': [0, -1.6],
    'text-anchor': 'top',
    'text-font': ['Open Sans Semibold', 'Arial Unicode MS Regular'],
  },
  paint: {
    'text-color': '#ffffff',
    'text-halo-color': '#040818',
    'text-halo-width': 1.4,
  },
};

const windArrowLayer = {
  id: 'wx-windarrows',
  type: 'symbol',
  source: 'wx-pts',
  filter: ['has', 'wind_direction_deg'],
  layout: {
    'text-field': '↑',
    'text-size': 18,
    'text-rotate': ['get', 'wind_direction_deg'],
    'text-rotation-alignment': 'map',
    'text-allow-overlap': true,
  },
  paint: { 'text-color': '#a3e635', 'text-halo-color': '#040818', 'text-halo-width': 1 },
};

// --- wind-field maths -------------------------------------------------------

/** Inverse-distance-weighted wind vector (m/s east, north) at a coordinate. */
function windAt(lon, lat, stations) {
  let su = 0, sv = 0, sw = 0;
  for (const s of stations) {
    const dlon = lon - s.lon;
    const dlat = lat - s.lat;
    const d2 = dlon * dlon + dlat * dlat + 0.6; // epsilon avoids singularity
    const w = 1 / (d2 * d2);
    // Open-Meteo wind_direction is the direction wind comes FROM — air moves toward +180.
    const moveDir = ((s.windDir + 180) * Math.PI) / 180;
    su += Math.sin(moveDir) * s.windSpeed * w;
    sv += Math.cos(moveDir) * s.windSpeed * w;
    sw += w;
  }
  if (sw === 0) return [0, 0, 0];
  const u = su / sw;
  const v = sv / sw;
  return [u, v, Math.hypot(u, v)];
}

function spawnParticle(bounds) {
  const lon = bounds.west + Math.random() * (bounds.east - bounds.west);
  const lat = bounds.south + Math.random() * (bounds.north - bounds.south);
  return {
    lon,
    lat,
    age: Math.floor(Math.random() * WIND_MAX_AGE),
    path: [[lon, lat]],
    speed: 0,
  };
}

// ---------------------------------------------------------------------------

export default function WeatherMode({ entities, layers, onLayerChange }) {
  const mapRef = useRef(null);
  const [mapReady, setMapReady] = useState(false);
  const [selected, setSelected] = useState(null);

  // RainViewer frames + animation cursor.
  const [frames, setFrames] = useState(null);
  const [frameIdx, setFrameIdx] = useState(0);
  const [playing, setPlaying] = useState(true);

  // Wind engine state (imperative).
  const stationsRef = useRef([]);
  const particlesRef = useRef([]);

  // GeoJSON for stations / heatmap (6 features — cheap to rebuild).
  const stationGeoJson = useMemo(() => ({
    type: 'FeatureCollection',
    features: entities
      .filter((e) => e.position)
      .map((e) => ({
        type: 'Feature',
        properties: { ...e.payload, recorded_at: e.recorded_at },
        geometry: {
          type: 'Point',
          coordinates: [e.position.longitude, e.position.latitude],
        },
      })),
  }), [entities]);

  // Keep the wind engine's station list current.
  useEffect(() => {
    stationsRef.current = entities
      .filter((e) => e.position)
      .map((e) => ({
        lon: e.position.longitude,
        lat: e.position.latitude,
        windSpeed: e.payload?.wind_speed_ms || 0,
        windDir: e.payload?.wind_direction_deg || 0,
      }));
  }, [entities]);

  // Fetch RainViewer frame catalog on mount; refresh every 5 min.
  useEffect(() => {
    let cancelled = false;
    const load = () => {
      fetchRainviewerFrames()
        .then((f) => { if (!cancelled) { setFrames(f); setFrameIdx(0); } })
        .catch((err) => { if (!cancelled) console.warn('rainviewer fetch failed', err); });
    };
    load();
    const id = setInterval(load, 5 * 60 * 1000);
    return () => { cancelled = true; clearInterval(id); };
  }, []);

  const onMapLoad = useCallback(() => {
    setMapReady(true);
  }, []);

  // Advance the radar/cloud frame cursor.
  useEffect(() => {
    if (!playing || !frames) return undefined;
    const id = setInterval(() => setFrameIdx((i) => i + 1), FRAME_MS);
    return () => clearInterval(id);
  }, [playing, frames]);

  // One radar + one cloud raster source — swap the tile template per frame
  // via setTiles rather than stacking N layers. Keeps tile I/O to a single
  // source instead of N, and cuts aborted-request noise on map teardown.
  useEffect(() => {
    const map = mapRef.current?.getMap();
    if (!map || !mapReady || !frames) return;

    const pick = (arr) => arr[((frameIdx % arr.length) + arr.length) % arr.length];

    if (frames.radar.length) {
      const src = map.getSource('wx-radar');
      if (src) src.setTiles([radarTileUrl(frames.host, pick(frames.radar))]);
      if (map.getLayer('wx-radar-layer')) {
        map.setPaintProperty(
          'wx-radar-layer', 'raster-opacity', layers.radar ? layers.opacity : 0,
        );
      }
    }
    if (frames.clouds.length) {
      const src = map.getSource('wx-cloud');
      if (src) src.setTiles([cloudTileUrl(frames.host, pick(frames.clouds))]);
      if (map.getLayer('wx-cloud-layer')) {
        map.setPaintProperty(
          'wx-cloud-layer', 'raster-opacity', layers.clouds ? layers.opacity * 0.85 : 0,
        );
      }
    }
  }, [frameIdx, layers, mapReady, frames]);

  // Animated wind-field particles — imperative setData loop (like AirMode).
  useEffect(() => {
    if (!mapReady) return undefined;
    const map = mapRef.current?.getMap();
    if (!map) return undefined;

    let raf = 0;
    let lastTick = 0;

    const tick = () => {
      const now = Date.now();
      if (now - lastTick >= 1000 / WIND_FPS) {
        lastTick = now;
        const stations = stationsRef.current;

        if (layers.windField && stations.length) {
          const b = map.getBounds();
          const bounds = {
            west: b.getWest(), east: b.getEast(),
            south: b.getSouth(), north: b.getNorth(),
          };
          let particles = particlesRef.current;
          if (particles.length !== WIND_PARTICLES) {
            particles = Array.from({ length: WIND_PARTICLES }, () => spawnParticle(bounds));
            particlesRef.current = particles;
          }

          const dt = 1 / WIND_FPS;
          const features = [];
          for (const p of particles) {
            const [u, v, spd] = windAt(p.lon, p.lat, stations);
            const latRad = (p.lat * Math.PI) / 180;
            p.lon += (u * WIND_GAIN * dt) / Math.max(0.2, Math.cos(latRad));
            p.lat += v * WIND_GAIN * dt;
            p.speed = spd;
            p.age += 1;
            p.path.push([p.lon, p.lat]);
            if (p.path.length > WIND_TRAIL) p.path.shift();

            const out =
              p.lon < bounds.west || p.lon > bounds.east ||
              p.lat < bounds.south || p.lat > bounds.north;
            if (p.age > WIND_MAX_AGE || out) {
              const np = spawnParticle(bounds);
              np.age = 0;
              Object.assign(p, np);
              continue;
            }
            if (p.path.length >= 2) {
              features.push({
                type: 'Feature',
                properties: {
                  speed: spd,
                  fade: 1 - p.age / WIND_MAX_AGE,
                },
                geometry: { type: 'LineString', coordinates: p.path.slice() },
              });
            }
          }
          const src = map.getSource('wx-wind');
          if (src) src.setData({ type: 'FeatureCollection', features });
        } else if (particlesRef.current.length) {
          // cleared — empty the source once
          particlesRef.current = [];
          const src = map.getSource('wx-wind');
          if (src) src.setData(EMPTY_FC);
        }
      }
      raf = requestAnimationFrame(tick);
    };

    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [mapReady, layers.windField]);

  const onClick = (event) => {
    const f = (event.features || [])[0];
    setSelected(f ? f.properties : null);
  };

  const stats = useMemo(() => {
    if (entities.length === 0) return { avg: 0, min: 99, max: -99, wind: 0 };
    let sum = 0, mn = 99, mx = -99, w = 0;
    for (const e of entities) {
      const t = e.payload?.temperature_c;
      if (typeof t === 'number') { sum += t; if (t < mn) mn = t; if (t > mx) mx = t; }
      if (typeof e.payload?.wind_speed_ms === 'number') w += e.payload.wind_speed_ms;
    }
    return { avg: sum / entities.length, min: mn, max: mx, wind: w / entities.length };
  }, [entities]);

  const activeRadarFrame = frames?.radar?.length
    ? frames.radar[((frameIdx % frames.radar.length) + frames.radar.length) % frames.radar.length]
    : null;

  // RainViewer's infrared satellite feed is intermittent — degrade gracefully.
  const cloudsAvailable = (frames?.clouds?.length || 0) > 0;

  // Stable initial tile templates; per-frame swaps happen imperatively above.
  const radarInitialTiles = useMemo(
    () => (frames?.radar?.length ? [radarTileUrl(frames.host, frames.radar[0])] : null),
    [frames],
  );
  const cloudInitialTiles = useMemo(
    () => (frames?.clouds?.length ? [cloudTileUrl(frames.host, frames.clouds[0])] : null),
    [frames],
  );

  return (
    <div className="mode-fade" style={{ position: 'absolute', inset: 0 }}>
      <MapGL
        ref={mapRef}
        mapStyle={MAP_STYLE}
        initialViewState={{ longitude: 20, latitude: 25, zoom: 1.5 }}
        onLoad={onMapLoad}
        onClick={onClick}
        interactiveLayerIds={['wx-stations']}
        attributionControl={{ compact: true }}
        style={{ position: 'absolute', inset: 0 }}
      >
        <NavigationControl position="bottom-right" showCompass={false} />

        {/* Temperature heatmap (bottom overlay) */}
        <Source id="wx-heat" type="geojson" data={stationGeoJson}>
          {layers.heatmap && <Layer {...heatmapLayer} />}
        </Source>

        {/* Animated infrared cloud overlay — single source, tiles swapped per frame */}
        {cloudInitialTiles && (
          <Source id="wx-cloud" type="raster" tiles={cloudInitialTiles} tileSize={256}>
            <Layer id="wx-cloud-layer" type="raster" paint={CLOUD_HIDDEN_PAINT} />
          </Source>
        )}

        {/* Animated precipitation radar overlay — single source, tiles swapped per frame */}
        {radarInitialTiles && (
          <Source id="wx-radar" type="raster" tiles={radarInitialTiles} tileSize={256}>
            <Layer id="wx-radar-layer" type="raster" paint={RADAR_HIDDEN_PAINT} />
          </Source>
        )}

        {/* Animated wind-field particles */}
        <Source id="wx-wind" type="geojson" data={EMPTY_FC}>
          {layers.windField && <Layer {...windFieldLayer} />}
        </Source>

        {/* Stations + arrows + labels (always on top) */}
        <Source id="wx-pts" type="geojson" data={stationGeoJson}>
          <Layer {...stationLayer} />
          {layers.windArrows && <Layer {...windArrowLayer} />}
          {layers.labels && <Layer {...stationLabelLayer} />}
        </Source>
      </MapGL>

      {/* Left sidebar — bounded vertical column: atmosphere (fixed) + stations (fill). */}
      <div className="sidebar-col sidebar-col-left">
        <GlassPanel title="Weather · Atmosphere" className="fixed">
          <div className="toggle-list" style={{ marginBottom: 12 }}>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={layers.radar}
                onChange={(e) => onLayerChange('radar', e.target.checked)}
              />
              <span>Precipitation radar</span>
              <span className={`live ${layers.radar && playing ? 'on' : ''}`} />
            </label>
            <label
              className="toggle-row"
              style={cloudsAvailable ? undefined : { opacity: 0.5 }}
            >
              <input
                type="checkbox"
                checked={layers.clouds && cloudsAvailable}
                disabled={!cloudsAvailable}
                onChange={(e) => onLayerChange('clouds', e.target.checked)}
              />
              <span>Infrared clouds</span>
              {!cloudsAvailable && <span className="count">no feed</span>}
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={layers.heatmap}
                onChange={(e) => onLayerChange('heatmap', e.target.checked)}
              />
              <span>Temperature heatmap</span>
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={layers.windField}
                onChange={(e) => onLayerChange('windField', e.target.checked)}
              />
              <span>Animated wind field</span>
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={layers.windArrows}
                onChange={(e) => onLayerChange('windArrows', e.target.checked)}
              />
              <span>Station wind arrows</span>
            </label>
            <label className="toggle-row">
              <input
                type="checkbox"
                checked={layers.labels}
                onChange={(e) => onLayerChange('labels', e.target.checked)}
              />
              <span>Temperature labels</span>
            </label>
          </div>

          {/* Overlay opacity */}
          <div className="label muted" style={{ fontSize: 10, letterSpacing: 1.2, marginBottom: 4 }}>
            OVERLAY OPACITY · {Math.round(layers.opacity * 100)}%
          </div>
          <input
            type="range"
            min="0.1"
            max="1"
            step="0.05"
            value={layers.opacity}
            onChange={(e) => onLayerChange('opacity', parseFloat(e.target.value))}
            style={{ width: '100%', accentColor: 'var(--accent)', marginBottom: 12 }}
          />

          {/* Radar timeline / playback */}
          <div className="toggle-row" style={{ marginBottom: 10 }}>
            <button
              className="chip"
              onClick={() => setPlaying((p) => !p)}
              style={{ padding: '2px 10px' }}
            >
              {playing ? '❚❚ Pause' : '▶ Play'}
            </button>
            <span className="count mono">
              {frames ? frameLabel(activeRadarFrame) : 'loading…'}
            </span>
          </div>

          <div className="label muted" style={{ fontSize: 10, letterSpacing: 1.2, marginBottom: 6 }}>
            TEMPERATURE
          </div>
          <div
            style={{
              height: 8,
              borderRadius: 4,
              background: `linear-gradient(90deg, ${TEMP_RAMP.filter((_, i) => i % 2 === 1).join(',')})`,
              marginBottom: 4,
            }}
          />
          <div className="dim" style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10 }}>
            <span>-30°C</span><span>0°C</span><span>15°C</span><span>25°C</span><span>35°C+</span>
          </div>
        </GlassPanel>

        {/* Stations list — `fill` consumes remaining vertical space inside
            the bounded left sidebar column. */}
        <GlassPanel title="Stations" className="fill">
          <ul className="entity-list">
            {entities.map((e) => (
              <li
                key={e.payload?.station_code}
                onClick={() => setSelected(e.payload)}
                className={selected?.station_code === e.payload?.station_code ? 'selected' : ''}
              >
                <span
                  className="swatch"
                  style={{
                    background: temperatureColor(e.payload?.temperature_c),
                    width: 8, height: 8, borderRadius: '50%',
                  }}
                />
                <span className="label">{e.payload?.station_name}</span>
                <span className="sub">{e.payload?.temperature_c?.toFixed?.(1)}°C</span>
              </li>
            ))}
            {entities.length === 0 && <li className="dim">no observations yet</li>}
          </ul>
        </GlassPanel>
      </div>

      {/* Right: network aggregate / station detail */}
      <div className="floating-panel right">
        <GlassPanel title={selected ? selected.station_name : 'Weather · Network'}>
          {!selected && (
            <div className="metric-grid">
              <MetricCard label="Stations" value={entities.length} accent="var(--wx)" />
              <MetricCard label="Avg temp" value={`${stats.avg.toFixed(1)}°C`} />
              <MetricCard label="Coldest" value={`${stats.min.toFixed(1)}°C`} />
              <MetricCard label="Hottest" value={`${stats.max.toFixed(1)}°C`} />
              <MetricCard label="Avg wind" value={`${stats.wind.toFixed(1)} m/s`} />
              <MetricCard
                label="Radar"
                value={frames ? `${frames.radar.length} frames` : '—'}
                sub={layers.radar ? (playing ? 'animating' : 'paused') : 'off'}
              />
            </div>
          )}
          {selected && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <div className="metric-grid three">
                <MetricCard
                  label="Temp"
                  value={`${selected.temperature_c?.toFixed?.(1)}°C`}
                  accent={temperatureColor(selected.temperature_c)}
                />
                <MetricCard label="Apparent" value={`${selected.apparent_temperature_c?.toFixed?.(1) ?? '—'}°C`} />
                <MetricCard label="Humidity" value={`${selected.humidity_pct ?? '—'}%`} />
                <MetricCard label="Pressure" value={`${selected.pressure_hpa?.toFixed?.(0) ?? '—'} hPa`} />
                <MetricCard
                  label="Wind"
                  value={`${selected.wind_speed_ms ?? '—'} m/s`}
                  sub={`${selected.wind_direction_deg ?? '—'}°`}
                />
                <MetricCard label="Cloud" value={`${selected.cloud_cover_pct ?? '—'}%`} />
              </div>
              <button className="chip" onClick={() => setSelected(null)} style={{ alignSelf: 'flex-start' }}>
                Clear selection
              </button>
            </div>
          )}
        </GlassPanel>
      </div>

    </div>
  );
}
