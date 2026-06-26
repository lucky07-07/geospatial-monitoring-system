# Streaming Module

Reusable Kafka producer/consumer utilities and sample pipelines for the
geospatial monitoring platform. Used by ingestion adapters (Phase 2) and
analytics jobs (PySpark) to publish/consume telemetry events.

## Layout

- `kafka_utils/` — shared producer/consumer wrappers and serializers
- `producers/` — sample data producers (synthetic feeds for testing)
- `consumers/` — sample consumers (logging, sinks, bridges)

## Run a sample producer

```bash
pip install -r requirements.txt
python -m producers.sample_satellite_producer
```

## Run a sample consumer

```bash
python -m consumers.sample_logger
```
