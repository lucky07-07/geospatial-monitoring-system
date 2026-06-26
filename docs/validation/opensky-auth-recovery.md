# OpenSky Authentication & Recovery — Validation

This document captures the dramatic operational change when OpenSky OAuth2
authentication was wired in during Phase 4.

## Before — anonymous tier

```
2026-05-15 05:39:58 HTTP GET https://opensky-network.org/api/states/all  "HTTP/1.1 429"
2026-05-15 05:39:58 opensky_rate_limited streak=1 backing_off=45s
2026-05-15 05:40:50 HTTP GET https://opensky-network.org/api/states/all  "HTTP/1.1 429"
2026-05-15 05:40:50 opensky_rate_limited streak=2 backing_off=90s
…
```

Snapshot store ended up showing **AIR=0** for minutes at a stretch.

## After — OAuth2 client credentials

```
2026-05-15 05:57:08 POST .../auth/realms/opensky-network/.../token "HTTP/1.1 200 OK"
2026-05-15 05:57:08 opensky_oauth_token_obtained expires_in=1800s
2026-05-15 05:57:09 GET https://opensky-network.org/api/states/all     "HTTP/1.1 200"
2026-05-15 05:57:38 aircraft_batch_published count=499
…
```

Steady state ~1,500 aircraft visible.

## Token lifecycle (verified)

1. First fetch on adapter startup → token obtained, cached in
   `_token_cache["token"]` with expiry timestamp.
2. Every subsequent call checks `_token_cache["exp"] - 30 > now` and reuses
   the same Bearer token.
3. On a 401 mid-flight, cache is invalidated and one retry is performed
   with a freshly fetched token.
4. After ~30 min the cached token nears expiry and the next fetch transparently
   gets a new one.

## What changed in code

`ingestion/aircraft/adapter.py`:
- New `_fetch_oauth_token()` helper with TTL cache
- `fetch_states()` now prefers `Authorization: Bearer <token>` over basic auth
- 401 → invalidate cache → single retry with fresh token

`ingestion/common/config.py`:
- New `opensky_client_id`, `opensky_client_secret`, `opensky_token_url` fields
- Legacy basic-auth fields still present as fallback

`docker-compose.yml`:
- Ingestion service env now passes `${OPENSKY_CLIENT_ID:-}` and
  `${OPENSKY_CLIENT_SECRET:-}` from the project `.env`

`scripts/sync_credentials.py`:
- Reads `credentials.json` (gitignored) → upserts into `.env` (gitignored)
- chmod 600 on the resulting `.env`
- Prints lengths only, never values

`.gitignore`:
- Added `credentials.json`, `credentials*.json`, `*.secret`,
  `ml/registry/*.pt`, `ml/registry/*.pkl`

## What the operator runs

```bash
# one-time setup or after rotation:
python scripts/sync_credentials.py
docker compose up -d --force-recreate ingestion
```

## Behaviour when credentials are absent

Adapter falls back to anonymous OpenSky access and the exponential backoff
keeps it alive but rate-limited. `AIR=0` periods are still visible.
Snapshot priming on backend startup keeps the dashboard populated with the
most recent PostGIS history during these gaps — see
[snapshot priming](../architecture/system-architecture.md#resilience-features).

## Why this fix matters

The Phase 4 predictive intelligence depends on a stable aircraft state
cache in the ML service. With anonymous OpenSky, aircraft data evaporates
periodically and the ML inference service has no state to predict from.
With OAuth2, the aircraft count is **steady at 1,200–1,500** and the
predictor consistently produces 400+ forecasts per cycle.

The dramatic inflection point is visible in the Analytics dashboard's
anomaly time-series — the moment OAuth2 came online, the anomaly count
went from 0 (no airborne population to flag from) to ~220 (large healthy
population with the expected statistical tail of outliers).
