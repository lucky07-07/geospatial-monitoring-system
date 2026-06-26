# Troubleshooting

Cataloguing every issue we've hit, with the fix and the lesson.

## "AIR=0 in the dashboard"

**Symptoms**: status bar reports `AIR 0` after a backend restart, even
though OpenSky is online.

**Cause**: in-memory snapshot store is empty until the next WS message —
and with anonymous OpenSky, the next message might be 10 minutes away (in
a 429 backoff window).

**Fix**: backend now **primes from PostGIS** on startup (Phase 4 fix).
Recent aircraft / satellite / weather rows are loaded into the snapshot
store before the WS bridge starts.

```bash
docker logs geo-backend 2>&1 | grep snapshot_primed
# expected: "snapshot_primed aircraft=1512 satellites=126 weather=6"
```

**Hard recovery** (if PostGIS is also empty): supply OpenSky OAuth2
credentials and restart ingestion — see "OpenSky rate-limited" below.

## OpenSky rate-limited (HTTP 429)

**Symptoms**: `geo-ingestion` logs show repeated `opensky_rate_limited
streak=N backing_off=…s`. AIR count slowly decays as old entries age out.

**Cause**: anonymous OpenSky tier is heavily throttled (a few hundred
requests/day).

**Fix**: switch to OAuth2:

```bash
# place credentials.json:
# {"clientId":"…","clientSecret":"…"}
python scripts/sync_credentials.py
docker compose up -d --force-recreate ingestion
```

Then confirm:

```bash
docker logs geo-ingestion 2>&1 | grep -E 'opensky_oauth|aircraft_batch_published' | tail -5
# expected:
#   opensky_oauth_token_obtained expires_in=1800s
#   aircraft_batch_published count=499
```

The adapter caches the token and refreshes it 30 s before expiry; a
mid-flight 401 invalidates the cache and retries once.

## Frontend tile fetch errors in the console

**Symptoms**: `TypeError: Failed to fetch` / `AbortError` referencing
`maplibre-gl-*.js` in the console.

**Cause**: benign aborted-tile fetches when a MapLibre layer is unmounted
during mode-switching or rapid `setTiles` swaps. These are not real
network errors.

**Why we know it's benign**: a steady-state weather-mode session generates
**0** fetch failures over 10 s. The errors only appear at mode-switch
boundaries. Documented in CLAUDE.md "Performance rules".

## Mode-switching causes blank canvas (browser only)

**Symptoms**: rapidly switching between Space and Air over many cycles
eventually shows a blank globe / map.

**Cause**: WebGL context exhaustion. Browsers limit to ~16 contexts. Each
mode switch creates a fresh context; Cesium / MapLibre destroy them on
unmount but a leaked context here or there eventually trips the cap.

**Fix**: reload the page (`Ctrl/Cmd-R`). The fresh page resets the context
budget. This is a test-session artefact — a user clicking between modes
occasionally will not hit it.

## "Ca is not a constructor" / "Rendering has stopped"

**Status**: fixed in Phase 3. The cause was importing `Map` from
`react-map-gl/maplibre` without an alias — minification mapped it to the
same identifier as the JS built-in `Map`, and `new Map()` in `useMemo`
callbacks would invoke the React component. Always import as:

```js
import { Map as MapGL, Source, Layer } from 'react-map-gl/maplibre';
```

## "default ion access token" banner in Cesium

**Symptoms**: yellow banner at the bottom of the globe view.

**Cause**: no Cesium Ion token configured.

**Fix** (optional): set `VITE_CESIUM_TOKEN` in `frontend/.env`. Without a
token Cesium still renders with the default basemap — fine for demos. For
production grade imagery, get a free token at https://cesium.com.

## SDF aircraft icons not rendering

**Status**: fixed in Phase 3.2. The cause was using an SDF image built from
hard-edged canvas shapes. We now use **pre-coloured raster icons** + a
`styleimagemissing` listener that re-adds them on demand. See
`frontend/src/utils/aircraftIcon.js`.

## ML predictions show "warming up"

**Symptoms**: `/predictions/satellite` or `/aircraft` returns 503 with
"warming up" message.

**Cause**: the ML service hasn't produced its first cycle yet — needs
~20 s after startup.

**Fix**: wait. After the first cycle the response is cached in the
in-memory `PredictionStore` and survives ML-service restarts (because the
backend re-reads the topic on startup via `auto_offset_reset=earliest`).

## Predictions report `forecasts=0`

**Cause**: the most recent telemetry batch is older than the staleness
threshold (`STALE_AFTER_S = 180 s` in `AirMode` and the predictor's
dead-reckoning baseline). With OpenSky 429-throttled this is normal.

**Fix**: switch to authenticated OpenSky (see above).

## Trainer skipped — "insufficient history"

**Symptoms**: `python -m ml.training.train_lstm` logs:

```
insufficient_history domain=aircraft windows=12 (need >=64) — keeping physics/statistical baseline
```

**Cause**: not enough supervised windows can be built from the available
history.

**Fix**: let the platform run for a few hours to accumulate history, then
re-run. The baseline keeps inference correct in the meantime.

## Frontend health pill shows "PROBING…" forever

**Cause**: `/api/v1/health` is unreachable from the browser.

**Possible reasons**:
- nginx config not proxying `/api` (check `docker/nginx.conf` is mounted)
- backend container down (`docker ps`)
- CORS — `CORS_ORIGINS` must be a JSON-array string, not a comma-list

Fix the CORS env if needed (see CLAUDE.md "Known fixes").

## Disk full during build

The `geo-ml` image is small (~250 MB), but if you add the training deps
(`ml/requirements-train.txt`) the image grows to ~1.8 GB (torch + pandas).
Run `docker system prune` to reclaim space.

## Postgres volume runaway

`prediction_log` is unbounded by design. After a few weeks of running the
table can grow large.

**Fix**: schedule

```sql
DELETE FROM prediction_log WHERE created_at < NOW() - INTERVAL '30 days';
DELETE FROM density_snapshot WHERE created_at < NOW() - INTERVAL '60 days';
```

(See [observability](observability.md) for a more complete retention plan.)

## How to capture fresh evidence when filing a bug

```bash
# Snapshot the running state:
docker ps --format '{{.Names}}\t{{.Status}}' > /tmp/geo-ps.txt
curl -sf http://localhost:8000/api/v1/health > /tmp/geo-health.json
curl -sf http://localhost:8000/api/v1/ml/status > /tmp/geo-ml.json
docker logs --since 5m geo-backend > /tmp/geo-backend.log
docker logs --since 5m geo-ml      > /tmp/geo-ml.log
docker logs --since 5m geo-ingestion > /tmp/geo-ingestion.log
python scripts/capture_screenshots.py   # writes to docs/assets/screenshots/
```

Then attach the bundle.
