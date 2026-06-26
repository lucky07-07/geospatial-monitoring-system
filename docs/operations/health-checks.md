# Health Checks & Probes

| Layer | Probe | Returns | Used by |
|---|---|---|---|
| Container | Docker healthcheck | exit code | `docker compose ps` |
| Liveness | `GET /api/v1/healthz` | `{status:"ok"}` | k8s liveness, frontend ping |
| Readiness | `GET /api/v1/readyz` | `{status, database}` | k8s readiness |
| Aggregate | `GET /api/v1/health` | per-component report | dashboard health pill |
| ML | `GET /api/v1/ml/status` | per-task model state | Analytics AI Ops panel |

## Per-component aggregate

`/api/v1/health` walks every critical subsystem and reports:

| Component | "up" means |
|---|---|
| `database`  | `SELECT 1` succeeds |
| `kafka`     | producer is connected |
| `websocket` | `manager` reports active channel count (always up) |
| `ingestion` | snapshot store has any entries — labels as `satellites=… aircraft=… weather=…` |
| `ml.satellite` | satellite prediction document present — labels as `forecasts=… conjunctions=… anomalies=… forecaster=…` |
| `ml.aircraft`  | aircraft prediction document present |

The aggregate `status` is `"healthy"` iff DB + Kafka + WS are all up. The
ingestion and ML components are **informational soft signals** that don't
flip the overall status to degraded — a brief ingestion pause does not
warrant an alert.

## Docker healthchecks (configured)

| Container | Test | Period | Action on failure |
|---|---|---|---|
| postgres | `pg_isready -U geo_admin -d geospatial` | 10s, 6 retries | restart by Docker |
| zookeeper | `echo srvr | nc localhost 2181` | 10s, 10 retries | restart |
| kafka | `kafka-broker-api-versions --bootstrap-server localhost:9092` | 15s, 8 retries | restart |
| backend | `curl http://localhost:8000/api/v1/healthz` | 30s, 3 retries | none (Docker default `no`) |
| frontend | `wget http://127.0.0.1/` | 30s, 3 retries | none |

`ingestion` and `ml` deliberately have no healthcheck — their lifecycle is
"long-running async loop"; absence of a healthcheck means Compose doesn't
report `unhealthy` based on a probe that would have to know about Kafka
liveness, etc. Both have `restart: unless-stopped` so a hard crash
auto-recovers.

## Quick health snapshot

```bash
docker compose ps --format '{{.Name}}: {{.Status}}'
curl -s http://localhost:8000/api/v1/health | jq '.components[] | {name, status, detail}'
curl -s http://localhost:8000/api/v1/ml/status | jq '{trained: .trained_models, tasks: [.tasks[] | {key, trained}]}'
```

Expected when the platform is healthy and ML is on baselines:

```
geo-postgres:   Up (healthy)
geo-zookeeper:  Up (healthy)
geo-kafka:      Up (healthy)
geo-backend:    Up (healthy)
geo-frontend:   Up (healthy)
geo-ml:         Up
geo-ingestion:  Up

{name: database,     status: up, detail: PostgreSQL + PostGIS}
{name: kafka,        status: up, detail: kafka:9092}
{name: websocket,    status: up, detail: channels: 0}
{name: ingestion,    status: up, detail: satellites=126 aircraft=1500+ weather=6}
{name: ml.satellite, status: up, detail: forecasts=100 …  forecaster=sgp4-physics-baseline}
{name: ml.aircraft,  status: up, detail: forecasts=400+ …  forecaster=dead-reckoning-baseline}

{trained: 0, tasks: [
  {key: satellite_forecaster,    trained: false}, …
]}
```

## Frontend health pill

Top-right corner of the TopNav:
- **HEALTHY** (green) — `/health.status == "healthy"`
- **DEGRADED** (red) — `/health.status == "degraded"`
- **PROBING…** (amber) — `/health` request failed or pending

Updates every 8 s via `useHealth(intervalMs=8000)`.

## What to look at when something feels off

1. `docker compose ps` — any container missing or unhealthy?
2. `/api/v1/health` — which component flipped to `down`?
3. `docker logs --tail 50 geo-{component}` — last 50 lines for that service.
4. `/api/v1/predictions` — are predictions still flowing?
5. Browser console (F12) — any new error families since last reload?

For domain-specific issues see [troubleshooting](troubleshooting.md).
