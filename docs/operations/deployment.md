# Deployment Guide

## Prerequisites

- Docker Desktop 4.x (or Docker Engine + Compose v2)
- Python 3.11 on the host (only for `scripts/sync_credentials.py` and offline training)
- ~3 GB free disk (Docker images + Postgres volume)
- Outbound HTTPS to:
  - `celestrak.org` (TLE catalog)
  - `opensky-network.org` + `auth.opensky-network.org` (OAuth2 + states)
  - `api.open-meteo.com`
  - `api.rainviewer.com` + `tilecache.rainviewer.com`
  - `basemaps.cartocdn.com` (frontend tiles)

## First-time setup

```bash
git clone <repo>
cd Project
cp .env.example .env                          # base postgres creds
```

### OpenSky OAuth2 credentials (recommended)

```bash
# Place your OpenSky client credentials JSON at the project root:
# credentials.json:  {"clientId":"…","clientSecret":"…"}
python scripts/sync_credentials.py
```

`scripts/sync_credentials.py`:
- reads `credentials.json` (gitignored)
- upserts `OPENSKY_CLIENT_ID` / `OPENSKY_CLIENT_SECRET` into `.env`
- prints lengths only (never values)

Without credentials the aircraft adapter falls back to anonymous OpenSky
access which is rate-limited and produces visible "AIR=0" drops during the
backoff windows.

## Bring up the stack

```bash
docker compose up -d --build
```

First boot pulls images and runs `database/init/01-init-postgis.sql`
(enables PostGIS + uuid-ossp). All 7 containers should be healthy in
~60 seconds.

| Service | Healthcheck |
|---|---|
| postgres | `pg_isready` |
| zookeeper | `echo srvr | nc localhost 2181` |
| kafka | `kafka-broker-api-versions` |
| backend | `GET /api/v1/healthz` |
| frontend | `wget http://127.0.0.1/` |
| ingestion, ml | no healthcheck — observed via logs |

## Verify it's working

```bash
docker compose ps            # all healthy / running
curl http://localhost:8000/api/v1/health    | jq .status         # "healthy"
curl http://localhost:8000/api/v1/predictions/satellite | jq .counts
curl http://localhost:8000/api/v1/predictions/aircraft  | jq .counts
open http://localhost:3000   # dashboard
```

The ML service will report `inference_skipped no_state_yet` for the first
~20 seconds before its state caches are populated. After that, every cycle
emits `*_prediction_published`.

## Routine operations

### Reload OpenSky credentials after rotation

```bash
python scripts/sync_credentials.py
docker compose up -d --force-recreate ingestion
```

### Refresh documentation screenshots

```bash
python scripts/capture_screenshots.py
```

Re-captures all mode screenshots from a live stack into `docs/assets/screenshots/`.

### Scheduled retraining

Recommended host-side cron / Task Scheduler entry:

```cron
# nightly at 03:00
0 3 * * *  cd /path/to/Project && \
           docker compose exec -T ml python -m ml.training.retrain >> /var/log/geo-retrain.log 2>&1
```

(Requires extending the `ml` image with `ml/requirements-train.txt` first.)

### Manually publishing synthetic test data

Useful during dev when OpenSky is rate-limited:

```bash
NOW=$(python -c "from datetime import datetime,timezone; print(datetime.now(timezone.utc).isoformat())")
curl -X POST http://localhost:8000/api/v1/streams/publish \
  -H 'Content-Type: application/json' -d "{
    \"domain\":\"aircraft\",\"source\":\"synthetic\",\"event_id\":\"TST-1\",
    \"recorded_at\":\"$NOW\",
    \"position\":{\"longitude\":-0.5,\"latitude\":51.5,\"altitude_m\":11000},
    \"payload\":{\"icao24\":\"TST-1\",\"callsign\":\"TST-1\",\"velocity_ms\":235,\"heading_deg\":90,\"on_ground\":false}
  }"
```

## Cold-start procedure (full restart from scratch)

```bash
# 1. confirm postgres data volume is still there (keeps history)
docker volume ls | grep postgres_data

# 2. start everything
docker compose up -d --build

# 3. wait for healthchecks
until [ "$(docker inspect -f '{{.State.Health.Status}}' geo-backend)" = "healthy" ]; do sleep 2; done
until [ "$(docker inspect -f '{{.State.Health.Status}}' geo-frontend)" = "healthy" ]; do sleep 2; done

# 4. priming will populate /latest from the existing PostGIS history
docker logs geo-backend 2>&1 | grep snapshot_primed
#  → e.g. "snapshot_primed aircraft=1512 satellites=126 weather=6"

# 5. open the dashboard
open http://localhost:3000

# 6. (optional) capture fresh documentation screenshots
python scripts/capture_screenshots.py
```

If the postgres volume is wiped, the system still recovers — it just needs
~60 s for the first ingestion batches to land. The frontend's
`useInitialSnapshot` hook + the live WS streams together populate the UI
without any priming.

## Container restart policies

- `ml` and `ingestion` are declared `restart: unless-stopped` — they'll
  recover from transient crashes (e.g. RainViewer slow tiles, brief OpenSky
  network blips).
- `backend` and `frontend` use Docker's default (`no`) but have liveness
  healthchecks; Kubernetes (see `kubernetes/`) would respawn them.

## Kubernetes

Manifests live under `kubernetes/` (Kustomize):

```bash
docker build -t geospatial/backend:0.1.0 -f docker/backend.Dockerfile .
docker build -t geospatial/frontend:0.1.0 -f docker/frontend.Dockerfile .
docker build -t geospatial/ml:0.4.0       -f docker/ml.Dockerfile .
docker build -t geospatial/ingestion:0.4.0 -f docker/ingestion.Dockerfile .

kubectl apply -k kubernetes/base
```

The base manifests target single-replica services. Production overlays
should add: 3-broker Kafka with KRaft, Postgres HA (Patroni / Citus), HPA
on the backend, ingress with TLS, and external-secret integration for the
OpenSky credentials.
