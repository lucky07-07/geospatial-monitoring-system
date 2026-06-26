from kafka import KafkaConsumer

from streaming.kafka_utils.config import streaming_config
from streaming.kafka_utils.serializers import json_deserializer


def build_consumer(topics: list[str], group_id: str | None = None, **overrides) -> KafkaConsumer:
    """Build a synchronous KafkaConsumer subscribed to the given topics."""
    options = {
        "bootstrap_servers": streaming_config.bootstrap_servers,
        "client_id": streaming_config.client_id,
        "group_id": group_id or streaming_config.group_id,
        "value_deserializer": json_deserializer,
        "key_deserializer": lambda k: k.decode("utf-8") if k else None,
        "auto_offset_reset": "latest",
        "enable_auto_commit": True,
    }
    options.update(overrides)
    return KafkaConsumer(*topics, **options)
