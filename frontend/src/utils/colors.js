// Color ramps for telemetry visualization.

function lerp(a, b, t) { return a + (b - a) * t; }
function rgb([r, g, b]) { return `rgb(${Math.round(r)},${Math.round(g)},${Math.round(b)})`; }

const ALT_STOPS = [
  [0,     [56, 189, 248]],   // surface — sky blue
  [3000,  [52, 211, 153]],   // turboprop — green
  [8000,  [251, 191, 36]],   // commercial — amber
  [12000, [251, 113, 36]],   // upper troposphere — orange
  [16000, [248, 113, 113]],  // stratosphere — red
];

export function altitudeColor(altM) {
  if (altM == null) return '#94a3b8';
  let lo = ALT_STOPS[0], hi = ALT_STOPS[ALT_STOPS.length - 1];
  for (let i = 0; i < ALT_STOPS.length - 1; i++) {
    if (altM >= ALT_STOPS[i][0] && altM <= ALT_STOPS[i + 1][0]) {
      lo = ALT_STOPS[i]; hi = ALT_STOPS[i + 1]; break;
    }
  }
  const t = (altM - lo[0]) / Math.max(1, (hi[0] - lo[0]));
  const c = [0, 1, 2].map((i) => lerp(lo[1][i], hi[1][i], Math.max(0, Math.min(1, t))));
  return rgb(c);
}

const TEMP_STOPS = [
  [-30, [148, 197, 255]],
  [0,   [56, 189, 248]],
  [15,  [134, 239, 172]],
  [25,  [251, 191, 36]],
  [35,  [248, 113, 113]],
];

export function temperatureColor(c) {
  if (c == null) return '#94a3b8';
  let lo = TEMP_STOPS[0], hi = TEMP_STOPS[TEMP_STOPS.length - 1];
  for (let i = 0; i < TEMP_STOPS.length - 1; i++) {
    if (c >= TEMP_STOPS[i][0] && c <= TEMP_STOPS[i + 1][0]) {
      lo = TEMP_STOPS[i]; hi = TEMP_STOPS[i + 1]; break;
    }
  }
  const t = (c - lo[0]) / Math.max(1, (hi[0] - lo[0]));
  const arr = [0, 1, 2].map((i) => lerp(lo[1][i], hi[1][i], Math.max(0, Math.min(1, t))));
  return rgb(arr);
}
