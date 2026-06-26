# Frontend Architecture

A single-page React 18 + Vite 5 dashboard with a tactical mode-switched UI:
**Space (3D Cesium) · Air (2D MapLibre) · Weather (MapLibre) · Analytics
(Recharts + MapLibre heatmap)**. Only one heavy visualization is mounted at
a time.

## Layout

```mermaid
flowchart TB
    APP[App.jsx<br/>mode router]
    TN[TopNav<br/>brand · mode switcher · search · health]
    SB[StatusBar<br/>UTC clock · counts · stream rate · health]
    APP --> TN
    APP --> SPACE[modes/SpaceMode.jsx]
    APP --> AIR[modes/AirMode.jsx]
    APP --> WX[modes/WeatherMode.jsx]
    APP --> AN[modes/AnalyticsMode.jsx]
    APP --> SB
```

Only the active mode mounts — this enforces the **single-viewport rule**
that prevents Cesium and MapLibre from both holding WebGL contexts.

## Hooks (shared state primitives)

| Hook | Responsibility |
|---|---|
| `useHealth(intervalMs)` | Polls `/api/v1/health`, surfaces the green/red pill |
| `useInitialSnapshot(domain, limit)` | Primes `/latest` on mount |
| `useLiveTelemetry(channel, {initial,cap,throttleMs})` | WS subscriber with 100 ms coalescing |
| `useStreamRates({windowSec})` | 1 Hz rolling event-rate per domain |
| `useEntityTrails(entities, getKey, opts)` | Per-entity trail history Map |
| `usePredictions(domain, {intervalMs})` | Polls `/api/v1/predictions/{domain}` every 15 s |
| `useMLStatus({intervalMs})` | Polls `/api/v1/ml/status` every 30 s |
| `usePredictionHistory(domain, {minutes,intervalMs})` | Backs the analytics timeline |

## Data flow per render

```
/latest (REST prime)
        │
        ▼                  WS /api/v1/ws/{domain}
   initialEntities ─────── newEnvelopes
                  │
                  ▼
            useLiveTelemetry — throttled Map<key,envelope>
                  │
                  ▼
              entities[]  (React state)
                  │
   ┌──────────────┼──────────────┐
   ▼              ▼              ▼
SpaceMode       AirMode      AnalyticsMode  …
   │              │              │
   │              ▼              ▼
   │      truthRef (imperative)  Recharts / MapLibre heatmap
   │      requestAnimationFrame
   │      → source.setData
   ▼
Cesium <Entity> + RectangleGraphics …

/api/v1/predictions/{domain} (every 15s, usePredictions hook)
        │
        ▼
   per-mode predictive overlays + AI Risk panel
```

## Performance pattern (high-frequency map updates)

```
WS frame (every few ms when busy)
        │
        ▼  100 ms throttle (useLiveTelemetry)
   entities re-render → truthRef update (useEffect)
                                 │
                                 ▼
                 rAF loop @ 20–24 fps
                                 │
                                 ▼ (imperative)
            map.getSource('aircraft').setData(featureCollection)
```

This is why **AirMode renders 1,500+ aircraft at smooth FPS**: React does not
re-render the map on every WS frame — it only updates a ref. A dedicated rAF
loop reads the ref, dead-reckons positions forward in time using the latest
velocity/heading, and calls `setData` directly on MapLibre's source.
Tightly-stable `data={EMPTY_FC}` props on `<Source>` prevent react-map-gl
from clobbering the imperative updates.

## Predictive overlays (per mode)

### Space (`modes/SpaceMode.jsx`)

- **Predicted density grid** — Cesium `<RectangleGraphics>` per cell from
  `prediction.density.cells`, alpha-scaled by predicted count.
- **Forecast trajectory** — `<PolylineGraphics>` from the selected
  satellite's `forecasts[*].path` + `<PointGraphics>` tick markers (every
  5 min). Cesium-portable: no `new Cesium.Foo()` constructors that
  vite-plugin-cesium can't intercept.
- **Anomaly halos** — translucent 26-px ring `<PointGraphics>` at each
  anomaly's current position.
- **AI conjunction lines** — risk-coloured `<PolylineGraphics>` between
  conjunction pair endpoints.
- **AI Risk panel** — bottom-right floating panel with model labels,
  conjunction list, anomaly list (clickable → selects on map).

### Air (`modes/AirMode.jsx`)

- **Predicted congestion heatmap** — MapLibre `heatmap` layer fed by
  `prediction.density.cells` (predicted > 0), `maxzoom: 5.5` so it fades
  before the tracking icons take over.
- **Forecast trajectory** — dashed cyan line + tick points for the selected
  aircraft (`line-dasharray: [2, 2.5]`).
- **Anomaly halos** — purple circle outlines at each anomalous aircraft.
- **AI Risk panel** — anomaly list, model labels, density-peak summary.

### Weather (`modes/WeatherMode.jsx`)

No prediction overlays today (weather predictions are not part of the
Phase 4 scoped slice). The mode focuses on observed atmospheric state:
- RainViewer animated radar + cloud tiles
- Temperature heatmap from station observations
- 280-particle animated wind field (IDW from station winds, imperative rAF)

### Analytics (`modes/AnalyticsMode.jsx`)

Documented separately in [analytics overview](#analytics-mode-layout) below.

## Analytics mode layout

The Analytics mode is a 12-column responsive intelligence grid:

```
Row 1 ─ Live counts (3) ─ Stream rate (4) ─ Ingestion 60s area chart (5)
Row 2 ─ AI Operational Intelligence (12)            ← 6 model tasks + 2 freshness cards
Row 3 ─ AI Alert feed (12)                          ← severity-ranked merged anomalies + conjunctions
Row 4 ─ Congestion heatmap (8) ─ Aircraft altitude (4)
Row 5 ─ Top countries (4) ─ Sat categories (4) ─ Conjunction risk (4)
Row 6 ─ Anomaly analytics (8) ─ Weather snapshot (4)
Row 7 ─ Cross-domain Weather × Airspace (12)
Row 8 ─ Timeline / prediction replay (12)
```

The AI Ops Intelligence row is the single most important addition: it shows
every model task's **active estimator** (baseline vs trained) with a pulsing
glow when trained — so the operator sees at a glance what's running.

## Cinematic theme primitives

| Element | Selector | Use |
|---|---|---|
| Glass panel | `.glass` | Backdrop blur + subtle border |
| AI glow | `.glass.ai-glow` | Cyan-toned border + outer glow on AI panels |
| Severity bars | `.severity-bar`, `.alert-row.severity-{high,medium,low}` | Risk colour-coding |
| Risk fill bar | `.risk-bar > .risk-fill` | Proportional conjunction risk |
| Status dot | `.status-dot.on` | Pulsing animation, ai-pulse keyframe |

Dark navy/black tactical theme with cyan/teal AI accents — see
`frontend/src/styles.css` for the full palette + design tokens.

## Build & dev

| Command | Purpose |
|---|---|
| `npm run dev` | Vite dev server on `:5173` with `/api` + `/ws` proxy to backend |
| `npm run build` | Production build to `dist/` |
| `npm run preview` | Serve the prod build on `:5173` |

The Docker frontend image runs the production build behind nginx — see
[`docker/frontend.Dockerfile`](../../docker/frontend.Dockerfile) and
[`docker/nginx.conf`](../../docker/nginx.conf).

## Known frontend constraints (from CLAUDE.md)

- **`Map as MapGL`** import alias is mandatory wherever react-map-gl is used
  — the React `Map` component shadows JS's built-in `Map`/`Set` constructors
  and breaks minified `useMemo` code. Caught + fixed during Phase 3.2.
- **No SDF aircraft icons** — pre-coloured raster planes only; a
  `styleimagemissing` listener re-registers them on demand.
- **Vite-plugin-cesium constructor caveat** — avoid `new Cesium.Cartesian3()`
  in JSX; use `Cesium.Cartesian3.fromDegrees()` instead. `Rectangle.fromDegrees`
  works the same way.
