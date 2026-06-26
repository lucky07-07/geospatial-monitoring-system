# Phase 3 — Cinematic Intelligence Dashboard

Goal: replace the Phase 2 dev UI with a production-grade, mode-switched,
cinematic dashboard that feels like a defense / aviation intelligence
platform.

## Delivered

### Core layout
- **TopNav** with brand mark + tactical mode switcher (Space / Air / Weather
  / Analytics) + global search + health pill
- **StatusBar** with UTC clock, per-domain counters, total tracks, stream
  rate, DB / Kafka / WS state
- **GlassPanel + MetricCard** primitives in a cinematic dark navy theme

### Space Intelligence (3D Cesium)
- Globe with category-filtered satellites (All / Active / ISS / Starlink /
  GPS / Weather / Science / Rocket)
- Live conjunction-proximity polylines (within 800 km)
- Orbit trails (rolling 30-point history)
- Selection: click → camera fly-to → metadata panel
- Tracks list (bottom-left)

### Air Intelligence (2D MapLibre) — Phase 3.1
- Dark CartoCDN basemap
- 1,500+ aircraft rendered with imperative `setData` rAF loop
- Cluster-overview ↔ live-tracking transition at zoom 5
- Pre-coloured raster plane icons (per altitude band) — Phase 3.2 fix
- `styleimagemissing` safety net
- Movement trails, dead-reckoning between updates
- Click-to-select telemetry panel

### Weather Intelligence — Phase 3.3
- Animated RainViewer radar tiles (single source + `setTiles` per frame —
  reduced tile-abort noise by ~8× vs. the original N-source design)
- Infrared cloud overlay (graceful "no feed" when RainViewer omits it)
- Temperature heatmap from station observations
- 280-particle animated wind field (IDW interpolation, rAF + `setData`)
- Opacity slider + play/pause + frame timestamp

### Analytics Mode (base version)
- Live counts, stream rate, ingestion area chart
- Congestion heatmap with per-domain selector
- Aircraft altitude distribution, top countries, satellite categories
- Weather snapshot list

## Performance pattern enshrined

1. **Throttle/coalesce** WebSocket-driven React state updates (~100 ms)
2. **Drive high-frequency map updates imperatively** — `setData` in a rAF
   loop at 20–24 fps, never through React re-render
3. **Stable refs** on react-map-gl `<Source data>` so imperative updates
   aren't clobbered
4. **Viewport culling + clustering** from MapLibre handle dense layers
5. **Dead-reckon stale tracks** to a max age then pin to last fix

## Known fixes that landed during Phase 3

- **MapLibre `Map` import alias** (`Map as MapGL`) — Phase 3.1. The React
  component shadowed JS's built-in `Map`/`Set` constructors and broke
  minified `useMemo` code.
- **Non-SDF raster aircraft icons** — Phase 3.2. SDF icons built from
  hard-edged canvas shapes rendered inconsistently across GPUs. Replaced
  with pre-coloured raster variants.
- **Weather `setTiles` single-source refactor** — Phase 3.3. Going from N
  parallel raster sources to one with `setTiles` per frame cut concurrent
  tile loads ~8× and the AbortError noise with it.

## Validation criteria (all met)

- All four modes mount and switch cleanly with smooth FPS
- Aircraft mode renders 1,500+ live icons with heading rotation
- Weather radar animates with timestamp readout
- Cross-mode state is preserved
- No Phase-3 console errors (only documented benign MapLibre tile-abort noise)

## Why it matters

Phase 3 transformed the platform from a useful streaming pipeline into a
**presentation-grade product**. The performance patterns it established
are what made Phase 4's predictive overlays viable without sacrificing
real-time interactivity.

[← Phase 2](phase-2-summary.md) · [Phase 4 →](phase-4-summary.md)
