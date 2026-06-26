# Chronological Timeline

A bird's-eye view of how the platform evolved.

```mermaid
timeline
    title GEO-INTEL evolution
    section Phase 1
      Core infra : FastAPI + Kafka + PostGIS + Docker + K8s skeleton
                 : TelemetryEnvelope contract
                 : Health probes
    section Phase 2
      Live ingestion : CelesTrak TLE + SGP4
                     : OpenSky anonymous
                     : Open-Meteo forecasts
                     : Persistence consumer
                     : /latest endpoints + WS bridge
                     : auto_offset_reset=earliest fix
                     : Exponential 429 backoff
    section Phase 3
      Cinematic UI : Mode-switched dashboard
                   : Space (Cesium) globe
                   : Phase 3.1 — Air (MapLibre) FlightRadar-style
                   : Phase 3.2 — Non-SDF raster icons
                   : Phase 3.3 — Weather (RainViewer, wind field)
                   : Analytics base
    section Phase 4
      Predictive AI : ml/ module (features, models, inference, training)
                    : SGP4 forecast + analytic conjunction
                    : Dead-reckoning aircraft forecast
                    : STGCN / GRU / LSTM / Isolation Forest archs
                    : Predictive overlays per mode
                    : Snapshot priming (AIR=0 fix)
                    : OpenSky OAuth2 (rate-limit fix)
                    : Analytics AI Ops Intelligence Center
                    : Timeline replay
```

## Architectural inflection points

| Decision | Phase | Impact |
|---|---|---|
| Kafka + envelope-as-contract | 1 | Every subsequent feature flows through the same shape |
| Persistence + snapshot store split | 2 | Decouples WS latency from DB write throughput |
| Imperative `setData` rAF rendering | 3.1 | Enabled 1,500+ aircraft at smooth FPS |
| Single-source `setTiles` for weather | 3.3 | 8× less tile I/O, drastically less abort noise |
| ML as its own container + Kafka topic | 4 | Predictions flow like telemetry, no special pipe |
| Baseline-or-trained with auto-upgrade | 4 | Real ML architecture; honest defaults; live training pickup |
| Snapshot priming from PostGIS | 4 | Eliminated the AIR=0 failure mode |
| OAuth2 with Bearer caching | 4 | Eliminated the OpenSky rate-limit failure mode |

## Hard-won fixes (in CLAUDE.md "Known fixes")

- Zookeeper healthcheck uses `srvr | nc localhost 2181` (`ruok` is disabled)
- `CORS_ORIGINS` must be a JSON-array string
- Backend consumer `auto_offset_reset=earliest`
- Frontend healthcheck uses `127.0.0.1` not `localhost`
- MapLibre `Map` import must be aliased (`Map as MapGL`)
- No SDF icons built from hard-edged canvas shapes
- vite-plugin-cesium can't intercept `new Cesium.X()` — use static factories
- OpenSky anonymous tier requires exponential backoff; OAuth2 eliminates it
