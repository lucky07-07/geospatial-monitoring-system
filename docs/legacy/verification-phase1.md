# Phase 1 Verification

Run these checks **before** moving to Phase 2 ingestion integration.

## Container health

```bash
docker compose ps
```

Every service should report `healthy` or `running`:

- `geo-postgres` — healthy
- `geo-zookeeper` — healthy
- `geo-kafka` — healthy
- `geo-backend` — healthy
- `geo-frontend` — running

## API checks

```bash
curl -fsS http://localhost:8000/api/v1/healthz
curl -fsS http://localhost:8000/api/v1/readyz
curl -fsS http://localhost:8000/api/v1/health | jq
curl -fsS http://localhost:8000/api/v1/streams | jq
```

## Database check

```bash
docker exec -it geo-postgres psql -U geo_admin -d geospatial \
  -c "SELECT PostGIS_full_version();"
```

## Kafka check

```bash
docker exec -it geo-kafka kafka-topics \
  --bootstrap-server localhost:9092 --list
```

## WebSocket check

```bash
wscat -c ws://localhost:8000/api/v1/ws/satellite
# Expect first frame: {"type": "subscribed", "channel": "satellite"}
```

## Phase 2 readiness statement

Once all of the above succeed, this Phase 1 build is **stable and healthy**
and the system is ready for Phase 2 — wiring real satellite/aircraft/weather
ingestion adapters to the Kafka topics defined in `streaming/kafka_utils/config.py`.
