# Observability

The platform doesn't currently ship a Prometheus / OpenTelemetry stack —
all observability is via:

1. **Structured logs** per container (`docker logs <container>`)
2. **Live health endpoints** (`/api/v1/health`, `/api/v1/ml/status`)
3. **Live in-memory stores** surfaced via REST:
   - `snapshot_store` — latest envelope per entity (per domain)
   - `prediction_store` — latest prediction document per domain
4. **PostGIS** — historical telemetry + the `prediction_log` table

## Log streams

| Container | Logger conventions | Hot keywords |
|---|---|---|
| `geo-backend` | `structlog` JSON-ish with key=value | `startup`, `snapshot_primed`, `kafka_producer_started`, `kafka_consumer_started` |
| `geo-ingestion` | `logging` per adapter | `*_batch_published`, `opensky_rate_limited`, `opensky_oauth_token_obtained` |
| `geo-ml` | `logging` per task | `*_prediction_published`, `inference_skipped no_state_yet`, `kafka_ready` |
| `geo-postgres` | stock Postgres logs | uninteresting for app debugging |
| `geo-kafka` | Confluent CP logs | `Joined group`, partition assignments |

## Logs to watch when bringing the system up

```bash
docker logs -f geo-backend  2>&1 | grep -E 'startup|snapshot_primed|kafka_(producer|consumer)'
docker logs -f geo-ingestion 2>&1 | grep -E 'adapter_starting|batch_published|opensky_(oauth|rate)'
docker logs -f geo-ml        2>&1 | grep -E 'kafka_ready|prediction_published|inference_skipped'
```

Steady-state: you should see one `satellite_prediction_published` and one
`aircraft_prediction_published` every ~20 s, with batch publishes
interleaved.

## In-memory store inspection (read-only)

```bash
# Snapshot store
curl -s http://localhost:8000/api/v1/satellites/latest?limit=3 | jq '.count'
curl -s http://localhost:8000/api/v1/aircraft/latest?limit=3  | jq '.count'

# Prediction store
curl -s http://localhost:8000/api/v1/predictions             | jq '.domains | map_values({counts, model})'
curl -s http://localhost:8000/api/v1/predictions/satellite   | jq '{model, counts, density: {peak_current, peak_predicted}}'

# ML registry status
curl -s http://localhost:8000/api/v1/ml/status | jq '{trained: .trained_models, total: .total_tasks}'

# Prediction history (for analytics)
curl -s 'http://localhost:8000/api/v1/predictions/history?domain=aircraft&minutes=30&limit=20' | jq '.count'
```

## PostGIS spot-checks

```bash
docker exec geo-postgres psql -U geo_admin -d geospatial -c "
SELECT
  (SELECT count(*) FROM satellite_telemetry WHERE recorded_at > now()-interval '1 hour') AS sat_1h,
  (SELECT count(*) FROM aircraft_telemetry  WHERE recorded_at > now()-interval '1 hour') AS air_1h,
  (SELECT count(*) FROM weather_observations WHERE recorded_at > now()-interval '1 hour') AS wx_1h,
  (SELECT count(*) FROM prediction_log      WHERE created_at > now()-interval '30 minutes') AS preds_30m;
"
```

## Frontend stream rates

The status bar's `STREAM N.N ev/s` metric is computed client-side by
`useStreamRates` — it samples WS frames per second across all three
channels. Values above ~25 ev/s indicate authenticated OpenSky firehose;
values near 1 ev/s with `AIR=0` indicate ingestion is stalled.

## Persistence writer queue

The persistence writer (`backend/app/services/persistence.py`) buffers up
to 10,000 envelopes before forced-flushing. If you see this in the logs:

```
persistence_queue_full dropping_envelope
```

then ingestion is outpacing PostGIS writes — typically only seen during a
back-pressured Postgres (e.g. mid-vacuum). The fix is either to scale
PostGIS or to raise `max_queue` in `PersistenceWriter.__init__`.

## Retention recommendations

| Table | Suggested retention | Why |
|---|---|---|
| `satellite_telemetry` | 7 days | small per-row size, supports forecasting features |
| `aircraft_telemetry` | 3 days | high write rate; older data has limited value |
| `weather_observations` | 30 days | small volume, useful for trend analysis |
| `density_snapshot` | 60 days | feeds STGCN training |
| `prediction_log` | 30 days | feeds analytics timeline; the recent 30 min are queried most |

Implement via a host cron (see [troubleshooting](troubleshooting.md#postgres-volume-runaway))
or PostgreSQL partition-by-day.

## What's missing (would be nice to add)

- **Prometheus metrics** on every service (`/metrics` endpoints)
- **OpenTelemetry tracing** for request flows through backend → Kafka → ML
- **Grafana dashboards** for the time-series view
- **Sentry / Bugsnag** for frontend error reporting

These are deferred to a future "production hardening" phase — see
[roadmap](../roadmap.md).
