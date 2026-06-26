# Health Summary

Snapshot of every health probe at preservation time.

## `docker ps` (filtered, geo-)

```
geo-frontend   Up 4 hours (healthy)     0.0.0.0:3000->80/tcp
geo-backend    Up 4 hours (healthy)     0.0.0.0:8000->8000/tcp
geo-ingestion  Up 4 hours
geo-ml         Up 4 hours
geo-postgres   Up 5 hours (healthy)     0.0.0.0:5432->5432/tcp
geo-kafka      Up 5 hours (healthy)     0.0.0.0:9092->9092/tcp, 0.0.0.0:29092->29092/tcp
geo-zookeeper  Up 5 hours (healthy)     0.0.0.0:2181->2181/tcp
```

## Active services + host ports

| Service | Host port | Purpose |
|---|---|---|
| frontend (nginx) | 3000 | Dashboard UI |
| backend (FastAPI) | 8000 | REST + WebSocket |
| postgres (PostGIS) | 5432 | Telemetry + ML feature tables |
| kafka | 9092 / 29092 | Broker (internal / external) |
| zookeeper | 2181 | Kafka coordination |
| ingestion | — | No host port (egress only) |
| ml | — | No host port (egress only) |

## Liveness / readiness

| Probe | URL | Status |
|---|---|---|
| Liveness | `GET /api/v1/healthz` | `{status:"ok"}` |
| Readiness | `GET /api/v1/readyz` | `{status:"ready", database:true}` |
| Frontend | `GET /` | 200 OK |

## Aggregate `/health` components

| Component | Status | Detail |
|---|---|---|
| database | up | PostgreSQL + PostGIS |
| kafka | up | kafka:9092 |
| websocket | up | (channel count varies) |
| ingestion | up | satellites=126 aircraft=1512 weather=6 |
| ml.satellite | up | forecasts=100 conjunctions=0 anomalies=5 forecaster=sgp4-physics-baseline |
| ml.aircraft | up | forecasts=459 conjunctions=0 anomalies=121 forecaster=dead-reckoning-baseline |

## ML registry

| Field | Value |
|---|---|
| `registry_dir` | `/app/ml/registry` (volume-mounted) |
| `registry_dir_exists` | true |
| `trained_models` | 0 |
| `total_tasks` | 6 |

All six tasks running on baselines. Adding any trained `.pt` / `.pkl` +
`.json` pair to the registry volume auto-upgrades inference on the next
20-second cycle.

## OAuth2 token

Acquired by the ingestion adapter on startup:
- token endpoint: `https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token`
- expiry: 1800 s (refreshed 30 s before expiry by the cached helper)
- credentials stored in `.env` via `scripts/sync_credentials.py` from
  `credentials.json` (both gitignored)
