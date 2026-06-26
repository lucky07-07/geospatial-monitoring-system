"""Sample consumer that subscribes to all telemetry topics and logs payloads.

Run with:
    python -m streaming.consumers.sample_logger
"""
from streaming.kafka_utils import build_consumer, streaming_config


def main() -> None:
    topics = [
        streaming_config.topic_satellite,
        streaming_config.topic_aircraft,
        streaming_config.topic_weather,
    ]
    consumer = build_consumer(topics=topics, group_id="geo-streaming-logger")
    print(f"Subscribed to: {topics}")
    try:
        for msg in consumer:
            print(f"[{msg.topic}] key={msg.key} value={msg.value}")
    except KeyboardInterrupt:
        pass
    finally:
        consumer.close()


if __name__ == "__main__":
    main()
