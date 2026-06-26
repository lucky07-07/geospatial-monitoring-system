# Phase 3 Verification — Intelligence Dashboard

The frontend has been rebuilt as a cinematic, mode-switched intelligence
platform. Backend, Kafka, ingestion, database, and WebSocket layers are
unchanged from Phase 2.

## What ships

```
frontend/src/
├── App.jsx                  mode router + global state
├── styles.css               cinematic dark theme + glassmorphism
├── components/
│   ├── TopNav.jsx           brand + tactical mode-switcher + search + health
│   ├── StatusBar.jsx        live UTC clock + counters + stream rate + health
│   ├── GlassPanel.jsx       reusable glass card
│   └── MetricCard.jsx       reusable KPI tile
├── modes/
│   ├── SpaceMode.jsx        3D Cesium globe + categories + conjunctions + trails
│   ├── AirMode.jsx          2D MapLibre + clustering + trails + altitude color
│   ├── WeatherMode.jsx      2D MapLibre + temp dots + wind arrows + station net
│   └── AnalyticsMode.jsx    counters + stream chart + heatmap + breakdowns
├── hooks/
│   ├── useHealth.js
│   ├── useInitialSnapshot.js
│   ├── useLiveTelemetry.js  throttled, snapshot-seeded WS subscriber
│   ├── useEntityTrails.js   per-entity rolling trail history
│   └── useStreamRates.js    rolling ev/s history per domain
├── services/
│   ├── api.js               REST client (incl. /latest endpoints)
│   └── websocket.js         channel WS factory
└── utils/
    ├── categories.js        satellite classification heuristics
    └── colors.js            altitude + temperature color ramps
```

## Mode behaviours

### Space Intelligence (3D)

- Cesium globe with smooth real-time satellite movement
- Category filter chips: All / Active / ISS-Crewed / Starlink / GPS / Weather / Science / Rocket
- Orbit trail polylines (rolling 30-point history per satellite)
- Conjunction proximity polylines for satellite pairs ≤ 800 km
- Selection: click any satellite to fly camera to it and see NORAD, altitude,
  velocity, inclination, last-update metadata
- Track list panel with live altitudes
- Awareness panel: track count, category count, conjunction count, mean altitude

### Air Intelligence (2D)

- MapLibre GL JS over CartoCDN Dark Matter basemap
- 800+ aircraft rendered with native GeoJSON source
- **Clustering** for dense airspace (Europe, NA Eastern seaboard, India)
- **Altitude-based coloring** (sky-blue → green → amber → orange → red)
- **Movement trails** as polylines (rolling 20-point history per aircraft)
- Search bar (callsign / ICAO24 / origin country)
- Click an aircraft to see callsign, country, altitude, speed, heading, coords
- Fleet panel: tracks, airborne, ground, avg + peak altitude

### Weather Intelligence

- 6 active stations rendered with temperature-ramped circles
- Temperature labels per station
- Wind direction arrows (rotated by `wind_direction_deg`)
- Network panel: stations, avg/coldest/hottest temps, avg wind
- Click a station for full payload (apparent temp, humidity, pressure, cloud)

### Analytics Intelligence

- Live counts grid (sat / aircraft / weather / total)
- Rolling 60-second stacked area chart of ingestion rate by domain (recharts)
- Per-domain stream-rate KPIs (smoothed ev/s)
- Congestion heatmap (MapLibre heatmap layer) switchable per domain
- Aircraft altitude distribution bar chart
- Top countries bar chart
- Satellite category breakdown bar chart
- Live weather snapshot list

## Cross-cutting features

- Single-viewport mode switching: only one heavy visualization mounted at a time
- Cinematic dark navy / black palette with glassmorphism panels
- Animated fade-in on mode entry
- Persistent layer state per mode
- Global search bar (keyboard `/` to focus, `Esc` to clear)
- Keyboard mode switching: `1` Space · `2` Air · `3` Weather · `4` Analytics
- WebSocket update throttling (100 ms) to bound React re-renders
- Initial snapshot prime via `/api/v1/{domain}/latest` so the first paint is
  populated without waiting for WS frames
- Health pill + status bar surface DB / Kafka / WS state

## Manual verification — actually executed in browser

| Mode | Verified | Notes |
| --- | --- | --- |
| Space (3D) | ✅ | 27 satellites + trails on Cesium globe, conjunctions 12 pairs, ISS/PROGRESS/CYGNUS/CREW DRAGON 12 visible by name |
| Air (2D) | ✅ | 800+ aircraft, dense clusters at 257 (NA), 135 (EU), 27 (ME), altitude legend gradient |
| Weather | ✅ | Sao Paulo 22°C, Mumbai 29.5°C, Sydney 15.1°C, Tokyo 14.2°C, NY 23.2°C, London 9.9°C |
| Analytics | ✅ | Live counts (27/880/6/913), stream chart with periodic spikes, congestion heatmap hot in EU/NA, altitude bar chart, top-countries bar chart, satellite categories bar chart, weather snapshot list |

| Backend / infra check | Status |
| --- | --- |
| `docker ps` — all six containers | healthy |
| `/api/v1/health` overall | healthy |
| `/api/v1/satellites/latest` | 27 items |
| `/api/v1/aircraft/latest` | 800+ items |
| `/api/v1/weather/latest` | 6 items |
| Persistence rows (Postgres) | growing continuously |

## Defect found and fixed during verification

`AnalyticsMode` imported MapLibre's React `Map` component as default, which
shadowed the JavaScript built-in `Map` constructor. The `useMemo` callbacks
in that file used `new Map()` to bucket satellites by category and aircraft
by country. After minification, `new Map()` became `new <ReactComponent>()`
which is not a constructor, crashing the mode with
`TypeError: <Ca> is not a constructor`. As a side effect, when the user
switched modes, the React error propagated up and Cesium's render loop
caught the unrecoverable state, emitting `Rendering has stopped`.

Fix: rename the import to `MapGL` across `AnalyticsMode`, `AirMode`, and
`WeatherMode` so the built-in `Map`/`Set` constructors remain accessible.
See [AnalyticsMode.jsx:2](frontend/src/modes/AnalyticsMode.jsx:2),
[AirMode.jsx:2](frontend/src/modes/AirMode.jsx:2),
[WeatherMode.jsx:2](frontend/src/modes/WeatherMode.jsx:2).

## Phase 3 sign-off

The platform is **ready for use**. All four intelligence modes operate
live against the Phase 2 backend with no frontend crashes, no broken
WebSocket connections, and no Cesium render-loop failures. Mode switching
is smooth (single mount/unmount per change, no GPU context exhaustion).
