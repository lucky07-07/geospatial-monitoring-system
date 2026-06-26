# Kafka Topology

Single-broker cluster fronted by Zookeeper. Topics are auto-created
(`KAFKA_AUTO_CREATE_TOPICS_ENABLE=true`) — listed below by category and
producer/consumer.

## Topics

| Topic | Producers | Consumers | Cadence | Key |
|---|---|---|---|---|
| `geo.satellite.telemetry` | `geo-ingestion` (satellite adapter) | `geo-backend`, `geo-ml` | ~10 s × 100 sats | `norad_id` |
| `geo.aircraft.telemetry`  | `geo-ingestion` (aircraft adapter) | `geo-backend`, `geo-ml` | ~60 s × 500–1500 | `icao24` |
| `geo.weather.observations`| `geo-ingestion` (weather adapter)  | `geo-backend`            | ~300 s × 6        | `station_code` |
| `geo.predictions.satellite` | `geo-ml`                         | `geo-backend`            | ~20 s             | `"satellite"` |
| `geo.predictions.aircraft`  | `geo-ml`                         | `geo-backend`            | ~20 s             | `"aircraft"`  |

## Producer/consumer graph

```mermaid
flowchart LR
    SAT[satellite adapter] -->|TelemetryEnvelope| T1[geo.satellite.telemetry]
    AC[aircraft adapter]   -->|TelemetryEnvelope| T2[geo.aircraft.telemetry]
    WX[weather adapter]    -->|TelemetryEnvelope| T3[geo.weather.observations]

    T1 --> BE[geo-backend bridge]
    T2 --> BE
    T3 --> BE
    T1 --> ML[geo-ml inference]
    T2 --> ML

    ML --> P1[geo.predictions.satellite]
    ML --> P2[geo.predictions.aircraft]
    P1 --> BE
    P2 --> BE

    BE --> SS[Snapshot store]
    BE --> PRS[Prediction store]
    BE --> WS[/WebSocket fan-out/]
    BE --> PG[(PostGIS)]

    classDef topic fill:#0e1530,stroke:#fbbf24,color:#e6ecff
    class T1,T2,T3,P1,P2 topic
```

## Listeners

The broker exposes **two listeners** so external dev tooling (kafka-console-
consumer, kcat) can connect from the host:

| Listener | Address | Use |
|---|---|---|
| INTERNAL | `kafka:9092` | All container-to-container traffic |
| EXTERNAL | `localhost:29092` | Host-side debugging |

## Consumer-group identities

| Group | Where | Purpose |
|---|---|---|
| `geo-backend-consumers-ws` | backend | Telemetry + prediction bridge → WS / snapshot stores |
| `geo-ml-consumers` | ml | ML state cache for satellites + aircraft |

Both use `auto_offset_reset=earliest` so that a backend restart can replay
the most recent published prediction immediately (Phase 2 fix — see
[CLAUDE.md](../../CLAUDE.md) "Known fixes").

## Backpressure / reliability notes

- Producers configured with `enable_idempotence=true`, `acks="all"`,
  `linger_ms=50` — no duplicates on retry.
- Backend bridge does **not** ack-block its main task on persistence (the
  persistence writer is a separate queue with a 200-event flush threshold).
- Prediction documents are large-ish (≤ 100 KB). 20 s cadence keeps broker
  load trivial.
- Topics use the default 1-partition / 1-replica config — fine for a
  single-broker dev cluster; production should bump partitions on the
  telemetry topics and use 3-replica.
