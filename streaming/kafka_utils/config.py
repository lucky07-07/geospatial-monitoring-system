import os
from dataclasses import dataclass


@dataclass(frozen=True)
class StreamingConfig:
    bootstrap_servers: str = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    client_id: str = os.environ.get("KAFKA_CLIENT_ID", "geo-streaming")
    group_id: str = os.environ.get("KAFKA_GROUP_ID", "geo-streaming-consumers")
    topic_satellite: str = os.environ.get(
        "KAFKA_TOPIC_SATELLITE", "geo.satellite.telemetry"
    )
    topic_aircraft: str = os.environ.get(
        "KAFKA_TOPIC_AIRCRAFT", "geo.aircraft.telemetry"
    )
    topic_weather: str = os.environ.get(
        "KAFKA_TOPIC_WEATHER", "geo.weather.observations"
    )


streaming_config = StreamingConfig()
