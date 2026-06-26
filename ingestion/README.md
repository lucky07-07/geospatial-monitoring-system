# Ingestion Module

Adapters that pull data from external geospatial sources and publish them as
canonical telemetry envelopes onto Kafka. Phase 1 only ships the scaffolding;
Phase 2 will plug in real APIs:

- `satellite/` — Celestrak / N2YO TLEs and SGP4 propagation
- `aircraft/` — OpenSky Network ADS-B feed
- `weather/` — OpenWeather / NOAA observation feeds

Each adapter is a self-contained Python module that:

1. Polls or subscribes to its upstream source.
2. Maps raw payloads to the shared `TelemetryEnvelope` schema.
3. Publishes to the correct Kafka topic via `streaming.kafka_utils`.

## Run an adapter

```bash
pip install -r requirements.txt
python -m ingestion.satellite.adapter --once  # phase 2
```
