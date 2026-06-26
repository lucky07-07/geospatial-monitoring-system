# Architecture — Phase 1

## High-level data flow

```
        +-------------+        +----------------+         +-------------+
        |  Ingestion  |  --->  |  Kafka topics  |  --->   |  Analytics  |
        |  adapters   |        |  (sat/air/wx)  |         |  (PySpark)  |
        +-------------+        +----------------+         +------+------+
                                       |                          |
                                       v                          v
                                +-------------+           +---------------+
                                |  FastAPI    |  <----->  |  PostGIS DB   |
                                |  backend    |           +---------------+
                                +------+------+
                                       | WebSocket / REST
                                       v
                                +-------------+
                                |  React +    |
                                |  CesiumJS   |
                                +-------------+
```

## Components

### FastAPI backend
- Async Python 3.11
- REST under `/api/v1`
- WebSocket fan-out under `/api/v1/ws/{channel}`
- Lifespan hook bridges Kafka topics to WebSocket channels by domain

### Kafka
- Three canonical topics
  - `geo.satellite.telemetry`
  - `geo.aircraft.telemetry`
  - `geo.weather.observations`
- All payloads carry the `TelemetryEnvelope` shape

### Database
- PostgreSQL 16 + PostGIS 3.4
- SQLAlchemy 2.0 (async) with `GeoAlchemy2`
- Domain tables for satellites, aircraft, weather + stream registry

### Frontend
- React 18, Vite 5
- CesiumJS via Resium for the 3D globe
- Real-time updates via WebSocket subscription per channel

## Scaling considerations

| Concern | Phase 1 baseline | Future direction |
| ------- | ---------------- | ---------------- |
| Backend | Single replica   | HPA on backend Deployment |
| Kafka | 1 broker, 1 ZK   | KRaft mode, 3+ brokers, partitioned topics |
| DB | Single Postgres  | Patroni / Citus / TimescaleDB |
| Analytics | Single Spark job | Spark on K8s, structured-streaming checkpoints in object storage |
| Frontend | Nginx static     | CDN-fronted static assets |
