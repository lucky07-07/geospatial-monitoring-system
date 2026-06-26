# Cold-Start Verification

Step-by-step procedure to verify the saved project can be restarted
cleanly from a stopped state, end-to-end. Confirms that the preserved
documentation in this repo is enough to bring the system back.

## Assumptions

- Repository checkout present
- Docker Desktop running
- (Optional but recommended) `credentials.json` in project root with
  OpenSky OAuth2 client credentials

## Procedure (~5 minutes)

```bash
cd /path/to/Project

# 1. Ensure base env file
test -f .env || cp .env.example .env

# 2. (Optional) Refresh OpenSky credentials from credentials.json
python scripts/sync_credentials.py        # safe to skip if no creds

# 3. Start the stack
docker compose up -d --build              # ~60 s first boot, faster on cached images
```

### Wait for healthy

```bash
until [ "$(docker inspect -f '{{.State.Health.Status}}' geo-backend 2>/dev/null)" = "healthy" ] && \
      [ "$(docker inspect -f '{{.State.Health.Status}}' geo-frontend 2>/dev/null)" = "healthy" ]; do
  sleep 2
done
docker compose ps --format '{{.Name}}: {{.Status}}'
```

Expected: seven `geo-*` containers — five `healthy` (postgres, zookeeper,
kafka, backend, frontend), two `running` (ingestion, ml).

## Functional acceptance — eight checks

### 1. Aggregate health

```bash
curl -s http://localhost:8000/api/v1/health | jq '.status'
# expected: "healthy"
```

### 2. Snapshot priming worked (if PostGIS has history)

```bash
docker logs geo-backend 2>&1 | grep snapshot_primed
# expected: snapshot_primed satellites=N aircraft=M weather=K
```

### 3. Ingestion publishing

```bash
docker logs --tail 50 geo-ingestion 2>&1 | grep batch_published | tail -3
# expected: at least satellite_batch_published count=100 and weather_batch_published count=6
# expected (with OAuth2): aircraft_batch_published count=400+
```

### 4. ML predictions publishing

```bash
docker logs --tail 50 geo-ml 2>&1 | grep prediction_published | tail -3
# expected:
#  satellite_prediction_published satellites=100 forecasts=100 …
#  aircraft_prediction_published aircraft=N forecasts=M …
```

### 5. REST surface alive

```bash
for ep in \
  /api/v1/health \
  /api/v1/satellites/latest?limit=1 \
  /api/v1/aircraft/latest?limit=1 \
  /api/v1/weather/latest?limit=1 \
  /api/v1/predictions/satellite \
  /api/v1/predictions/aircraft \
  /api/v1/ml/status \
  /api/v1/predictions/history?domain=satellite\&minutes=30
do
  code=$(curl -s -o /dev/null -w '%{http_code}' "http://localhost:8000$ep")
  echo "$code  $ep"
done
# expected: 200 across the board (predictions may return 503 for ~20 s after cold start)
```

### 6. ML registry mount

```bash
curl -s http://localhost:8000/api/v1/ml/status | jq '{exists: .registry_dir_exists, trained: .trained_models}'
# expected: {"exists": true, "trained": 0}  (or > 0 if you've trained models)
```

### 7. WebSocket channels reachable

```bash
python -c "
import asyncio, json, websockets
async def main():
    async with websockets.connect('ws://localhost:8000/api/v1/ws/aircraft', open_timeout=5) as ws:
        sub = json.loads(await asyncio.wait_for(ws.recv(), timeout=5))
        print('aircraft channel:', sub)
asyncio.run(main())
"
# expected: {'type': 'subscribed', 'channel': 'aircraft'}
```

### 8. Dashboard renders

Open <http://localhost:3000>. Expected — header reads `GEO·INTEL ·
MULTI-DOMAIN SITUATIONAL AWARENESS`, top-right pill reads `HEALTHY`,
status-bar counts populated, Space mode shows a globe.

## Refresh documentation screenshots

```bash
python scripts/capture_screenshots.py
```

Re-saves all 7 mode screenshots in `docs/assets/screenshots/`. Run after
any UI change to keep the docs in sync.

## If something fails

Walk the [troubleshooting catalogue](troubleshooting.md). Most cold-start
failures fall into one of:

- `AIR=0` for >2 min → see [troubleshooting #1](troubleshooting.md#air0-in-the-dashboard) and [OpenSky recovery](../validation/opensky-auth-recovery.md)
- Predictions endpoint returning 503 → ML service still warming up; wait ~30 s
- Frontend `PROBING…` health pill → check nginx proxy config + CORS env
- Postgres volume missing → first start works but priming finds 0 history; fixes itself after first ingestion batch lands

## Tearing the stack down

```bash
docker compose down              # keeps volumes (postgres data + ml_registry survive)
docker compose down -v           # also removes named volumes (full reset)
```

Note: `docker compose down -v` deletes all accumulated telemetry history.
After a `-v` teardown the stack still comes up healthy but starts from
empty PostGIS — `snapshot_primed` will report zeros until ingestion lands
the first batch.
