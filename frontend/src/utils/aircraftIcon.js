// Pre-coloured top-down aircraft icons for MapLibre.
//
// These are plain (non-SDF) raster icons. We deliberately avoid SDF here:
// an SDF built from a hard-edged canvas shape is not a true signed distance
// field, so it renders inconsistently across GPUs/drivers (often invisible).
// Instead we bake one icon per altitude band and pick it with a `step`
// expression — raster icons render identically everywhere.

// Altitude band id -> fill colour (mirrors the ALT_RAMP used elsewhere).
export const PLANE_ICONS = {
  'plane-0': '#38bdf8', // surface / low
  'plane-1': '#34d399', // ~3 km
  'plane-2': '#fbbf24', // ~8 km
  'plane-3': '#fb923c', // ~12 km
  'plane-4': '#f87171', // ~16 km+
  'plane-sel': '#e6ecff', // selected highlight
};

// `icon-image` expression: altitude (m) -> band id.
export const ICON_IMAGE_EXPRESSION = [
  'step',
  ['coalesce', ['get', 'altitude_m'], 0],
  'plane-0',
  1500, 'plane-1',
  5500, 'plane-2',
  10000, 'plane-3',
  14000, 'plane-4',
];

function tracePlane(ctx, s) {
  ctx.beginPath();
  // nose
  ctx.moveTo(0, -s * 0.92);
  // right fuselage -> wing root
  ctx.lineTo(s * 0.10, -s * 0.30);
  // right wing
  ctx.lineTo(s * 0.92, s * 0.20);
  ctx.lineTo(s * 0.92, s * 0.36);
  ctx.lineTo(s * 0.10, s * 0.06);
  // right fuselage -> tailplane
  ctx.lineTo(s * 0.10, s * 0.52);
  ctx.lineTo(s * 0.40, s * 0.78);
  ctx.lineTo(s * 0.40, s * 0.90);
  ctx.lineTo(0, s * 0.66);
  // mirror — left side
  ctx.lineTo(-s * 0.40, s * 0.90);
  ctx.lineTo(-s * 0.40, s * 0.78);
  ctx.lineTo(-s * 0.10, s * 0.52);
  ctx.lineTo(-s * 0.10, s * 0.06);
  ctx.lineTo(-s * 0.92, s * 0.36);
  ctx.lineTo(-s * 0.92, s * 0.20);
  ctx.lineTo(-s * 0.10, -s * 0.30);
  ctx.closePath();
}

/**
 * Build one aircraft icon as ImageData. Drawn pointing NORTH (up) so a
 * MapLibre `icon-rotate` of `heading_deg` orients it along the track.
 * A dark outline is baked in so the icon reads on any basemap.
 */
export function makeAircraftIcon(size = 64, color = '#ffffff') {
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d');
  ctx.translate(size / 2, size / 2);
  const s = size / 2 - 3; // leave room for the outline stroke

  // dark outline
  ctx.lineJoin = 'round';
  ctx.lineWidth = Math.max(3, size * 0.07);
  ctx.strokeStyle = 'rgba(3, 6, 15, 0.95)';
  tracePlane(ctx, s);
  ctx.stroke();

  // coloured fill
  ctx.fillStyle = color;
  tracePlane(ctx, s);
  ctx.fill();

  return ctx.getImageData(0, 0, size, size);
}

/** Register every altitude-band icon on a map (idempotent). */
export function registerAircraftIcons(map) {
  for (const [id, color] of Object.entries(PLANE_ICONS)) {
    if (!map.hasImage(id)) {
      map.addImage(id, makeAircraftIcon(64, color), { pixelRatio: 2 });
    }
  }
}
