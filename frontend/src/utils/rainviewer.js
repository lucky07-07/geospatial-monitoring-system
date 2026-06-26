// RainViewer free public weather-tile API (no key required).
// Provides animated precipitation radar + infrared cloud frames.
// Docs: https://www.rainviewer.com/api.html

const API = 'https://api.rainviewer.com/public/weather-maps.json';

// How many frames to keep — capped for tile-load performance.
const MAX_RADAR_FRAMES = 10;
const MAX_CLOUD_FRAMES = 8;

/**
 * Fetch the current radar + cloud frame catalog.
 * Returns { host, radar: [{time,path}], clouds: [{time,path}], generated }.
 */
export async function fetchRainviewerFrames() {
  const res = await fetch(API, { cache: 'no-store' });
  if (!res.ok) throw new Error(`rainviewer ${res.status}`);
  const data = await res.json();

  const host = data.host;
  const past = data.radar?.past || [];
  const nowcast = data.radar?.nowcast || [];
  // recent history + short forecast
  const radar = [...past.slice(-(MAX_RADAR_FRAMES - 2)), ...nowcast.slice(0, 2)];
  const clouds = (data.satellite?.infrared || []).slice(-MAX_CLOUD_FRAMES);

  return { host, radar, clouds, generated: data.generated };
}

// Tile templates. color schemes: radar 4 = "Universal Blue"-ish; smooth=1, snow=1.
export function radarTileUrl(host, frame) {
  return `${host}${frame.path}/256/{z}/{x}/{y}/4/1_1.png`;
}

export function cloudTileUrl(host, frame) {
  return `${host}${frame.path}/256/{z}/{x}/{y}/0/0_0.png`;
}

export function frameLabel(frame) {
  if (!frame) return '—';
  const d = new Date(frame.time * 1000);
  const pad = (n) => String(n).padStart(2, '0');
  return `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}Z`;
}
