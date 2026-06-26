import json
from typing import Any


def json_serializer(value: Any) -> bytes:
    return json.dumps(value, default=str).encode("utf-8")


def json_deserializer(raw: bytes) -> Any:
    if raw is None:
        return None
    return json.loads(raw.decode("utf-8"))
