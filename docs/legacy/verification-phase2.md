# Phase 2 Verification

Run these checks **after** rebuilding the stack with the new `ingestion`
service. Note: live ingestion from CelesTrak / OpenSky / Open-Meteo requires
outbound internet from the Docker host.

## 1. Rebuild and bring up the stack

```bash
docker compose build
docker compose up -d
docker compose ps
```

Expected services: `geo-postgres`, `geo-zookeeper`, `geo-kafka`, `geo-backend`,
`geo-frontend`, `geo-ingestion` — all `healthy` (or `running` for ingestion
which has no healthcheck).

## 2. Kafka topics receiving live data

```bash
docker exec -it geo-kafka kafka-topics \
  --bootstrap-server localhost:9092 --list
```

Expect to see `geo.satellite.telemetry`, `geo.aircraft.telemetry`,
`geo.weather.observations`. Auto-create is on so topics appear after the
first publish.

Tail the satellite topic:

```bash
docker exec -it geo-kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic geo.satellite.telemetry --from-beginning --max-messages 3
```

You should see TelemetryEnvelope JSON. Repeat for the other two topics.

## 3. Backend APIs

```bash
curl -fsS http://localhost:8000/api/v1/health           | jq
curl -fsS http://localhost:8000/api/v1/satellites/latest?limit=5 | jq '.count'
curl -fsS http://localhost:8000/api/v1/aircraft/latest?limit=5   | jq '.count'
curl -fsS http://localhost:8000/api/v1/weather/latest?limit=5    | jq '.count'
```

`/health` should report:

```json
{
  "status": "healthy",
  "components": [
    {"name": "database",   "status": "up"},
    {"name": "kafka",      "status": "up"},
    {"name": "websocket",  "status": "up"},
    {"name": "ingestion",  "status": "up",
     "detail": "satellites=40 aircraft=500 weather=6"}
  ]
}
```

## 4. WebSocket streams

```bash
wscat -c ws://localhost:8000/api/v1/ws/satellite
# Expect: {"type":"subscribed","channel":"satellite"}
# Followed by: {"type":"telemetry", "topic":"geo.satellite.telemetry", ...}
```

Repeat for `aircraft` and `weather`.

## 5. PostgreSQL / PostGIS persistence

```bash
docker exec -it geo-postgres psql -U geo_admin -d geospatial -c "
SELECT
  (SELECT count(*) FROM satellites)            AS satellites,
  (SELECT count(*) FROM satellite_telemetry)   AS sat_telemetry,
  (SELECT count(*) FROM aircraft)              AS aircraft,
  (SELECT count(*) FROM aircraft_telemetry)    AS ac_telemetry,
  (SELECT count(*) FROM weather_stations)      AS stations,
  (SELECT count(*) FROM weather_observations)  AS observations;
"
```

All counters should be non-zero within ~60 seconds of startup. Also check
PostGIS geometry storage:

```bash
docker exec -it geo-postgres psql -U geo_admin -d geospatial -c "
SELECT name, ST_AsText(position) FROM satellite_telemetry st
JOIN satellites s ON s.id = st.satellite_id
ORDER BY st.recorded_at DESC LIMIT 3;
"
```

## 6. Frontend (Cesium globe)

Open http://localhost:3000:

- Header pill reports `healthy · v0.1.0`
- Sidebar shows three layer toggles with live (green) dots:
  satellites, aircraft, weather, each with a non-zero entity count
- Globe renders blue dots (satellites), green dots (aircraft), and yellow
  dots with temperature labels (weather stations)
- Toggling a layer hides/shows that domain's entities
- Telemetry feed panels at the bottom of the sidebar update continuously

## 7. Ingestion adapter logs

```bash
docker logs -f geo-ingestion
```

Expect lines such as:

```
ingestion.satellite satellite_batch_published count=40
ingestion.aircraft  aircraft_batch_published count=N
ingestion.weather   weather_batch_published count=6
```

## Phase 2 sign-off checklist

- [ ] `docker compose ps` — all containers healthy / running
- [ ] Kafka topics list contains the three telemetry topics
- [ ] Console consumer shows live envelopes for each topic
- [ ] `/api/v1/health` reports `healthy`
- [ ] `/api/v1/satellites/latest` returns >0 items
- [ ] `/api/v1/aircraft/latest` returns >0 items
- [ ] `/api/v1/weather/latest` returns >0 items
- [ ] WebSocket subscriptions deliver `telemetry` frames per channel
- [ ] PostGIS tables have rows; `ST_AsText(position)` returns valid points
- [ ] Frontend renders moving satellites + live aircraft + weather labels
- [ ] Layer toggles work
- [ ] No services in `Restarting` state, no errors in `docker logs`

Once all checkboxes are green, **Phase 2 is complete** and the system is
ready for **Phase 3 — intelligence dashboards** (analytics layers, alerts,
historical trend views, geospatial filters).
