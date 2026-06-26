"""Peek N messages from each telemetry topic — confirms Kafka is producing.

    docker exec geo-spark python /app/analytics/scripts/check_kafka.py

Uses kafka-python (already pulled in transitively by PySpark) so it does not
need a Spark session — fast diagnostic, completes in a few seconds.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Iterable

try:
    from kafka import KafkaConsumer  # type: ignore
except Exception as exc:  # pragma: no cover
    print(f"[check_kafka] kafka-python not importable: {exc}")
    sys.exit(2)


BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
TOPICS = [
    os.environ.get("KAFKA_TOPIC_SATELLITE", "geo.satellite.telemetry"),
    os.environ.get("KAFKA_TOPIC_AIRCRAFT", "geo.aircraft.telemetry"),
    os.environ.get("KAFKA_TOPIC_WEATHER", "geo.weather.observations"),
]
MAX_MSGS = int(os.environ.get("CHECK_KAFKA_LIMIT", "3"))
TIMEOUT_MS = int(os.environ.get("CHECK_KAFKA_TIMEOUT_MS", "8000"))


def _peek(topic: str) -> Iterable[dict]:
    consumer = KafkaConsumer(
        topic,
        bootstrap_servers=BOOTSTRAP,
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        consumer_timeout_ms=TIMEOUT_MS,
        group_id=None,  # avoid joining a real consumer group
    )
    try:
        for i, m in enumerate(consumer):
            if i >= MAX_MSGS:
                break
            try:
                yield json.loads(m.value)
            except Exception:
                yield {"_raw": m.value[:200].decode("utf-8", "replace")}
    finally:
        consumer.close()


def main() -> int:
    print(f"[check_kafka] bootstrap={BOOTSTRAP}  topics={TOPICS}  max_msgs={MAX_MSGS}")
    overall_ok = True
    for t in TOPICS:
        try:
            msgs = list(_peek(t))
        except Exception as exc:
            print(f"[check_kafka] {t}  ERROR: {exc}")
            overall_ok = False
            continue
        if not msgs:
            print(f"[check_kafka] {t}  NO MESSAGES received within {TIMEOUT_MS} ms")
            overall_ok = False
            continue
        # Verify recorded_at presence + ISO 8601 shape.
        first = msgs[0]
        rec = first.get("recorded_at")
        ok = isinstance(rec, str) and "T" in rec
        print(
            f"[check_kafka] {t}  msgs={len(msgs)}  "
            f"recorded_at_present={bool(rec)}  iso_t_separator={ok}  "
            f"sample_recorded_at={rec}"
        )
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
