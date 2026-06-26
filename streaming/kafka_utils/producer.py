from kafka import KafkaProducer

from streaming.kafka_utils.config import streaming_config
from streaming.kafka_utils.serializers import json_serializer


def build_producer(**overrides) -> KafkaProducer:
    """Build a synchronous KafkaProducer with sensible production defaults."""
    options = {
        "bootstrap_servers": streaming_config.bootstrap_servers,
        "client_id": streaming_config.client_id,
        "value_serializer": json_serializer,
        "key_serializer": lambda k: k.encode("utf-8") if k else None,
        "acks": "all",
        "linger_ms": 50,
        "retries": 5,
        "enable_idempotence": True,
    }
    options.update(overrides)
    return KafkaProducer(**options)
