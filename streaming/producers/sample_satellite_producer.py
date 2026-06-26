"""Sample synthetic satellite telemetry producer.

Run with:
    python -m streaming.producers.sample_satellite_producer
"""
import random
import time
import uuid
from datetime import datetime, timezone

from streaming.kafka_utils import build_producer, streaming_config


def make_event() -> dict:
    return {
        "domain": "satellite",
        "source": "synthetic-feed",
        "event_id": str(uuid.uuid4()),
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "position": {
            "longitude": random.uniform(-180, 180),
            "latitude": random.uniform(-90, 90),
            "altitude_m": random.uniform(400_000, 800_000),
        },
        "payload": {
            "satellite_name": random.choice(["ISS", "STARLINK-1007", "AQUA", "TERRA"]),
            "velocity_kms": random.uniform(7.5, 7.9),
        },
    }


def main(rate_per_sec: float = 2.0) -> None:
    producer = build_producer()
    topic = streaming_config.topic_satellite
    delay = 1.0 / rate_per_sec
    print(f"Publishing synthetic satellite events to '{topic}'")
    try:
        while True:
            event = make_event()
            producer.send(topic, key=event["event_id"], value=event)
            print(f"sent {event['event_id']}")
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        producer.flush()
        producer.close()


if __name__ == "__main__":
    main()
