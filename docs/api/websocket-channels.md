# WebSocket Channels

The backend exposes a per-channel WebSocket endpoint that fans Kafka
messages out to connected browsers. The frontend uses one WS per domain.

## Endpoint pattern

```
ws://localhost:8000/api/v1/ws/{channel}
```

| Channel | Source topic | Frame shape |
|---|---|---|
| `satellite` | `geo.satellite.telemetry` | `{type:"telemetry", topic, key, value}` |
| `aircraft`  | `geo.aircraft.telemetry`  | `{type:"telemetry", topic, key, value}` |
| `weather`   | `geo.weather.observations` | `{type:"telemetry", topic, key, value}` |
| `predictions` | `geo.predictions.{satellite,aircraft}` | `{type:"prediction", domain, value}` |

## Handshake frame

Immediately after `accept`, the server sends:

```json
{ "type": "subscribed", "channel": "aircraft" }
```

## Telemetry frame

```jsonc
{
  "type": "telemetry",
  "topic": "geo.aircraft.telemetry",
  "key":   "4400c8",
  "value": {  // TelemetryEnvelope
    "domain": "aircraft",
    "source": "opensky",
    "event_id": "…",
    "recorded_at": "2026-05-15T10:00:00Z",
    "position": { "longitude":  …, "latitude":  …, "altitude_m": … },
    "payload":  { "icao24": …, "callsign": …, "velocity_ms": …, … }
  }
}
```

## Prediction frame

```jsonc
{
  "type": "prediction",
  "domain": "aircraft",
  "value":  { /* full prediction document — see /api/v1/predictions/aircraft */ }
}
```

## Client semantics

- **Ping**: client may send `{"type":"ping"}` and will receive `{"type":"pong"}`.
- **Unknown messages** are echoed back to the channel as
  `{"type":"client_message","data":…}` — mainly used for development.
- **Reconnects**: the frontend's hooks reconnect transparently; consumer
  groups on the backend use `auto_offset_reset=earliest` so very recent
  predictions are replayed even after a brief outage.

## Throughput characteristics

| Channel | Steady-state rate (after Phase-4 OpenSky auth) |
|---|---|
| `satellite`   | ~ 10 frames/s (100 sats × 1/10 s) |
| `aircraft`    | bursty: ~ 500–1500 frames every 60 s |
| `weather`     | ~ 6 frames every 300 s |
| `predictions` | ~ 1 frame per 20 s per domain |

The frontend's `useLiveTelemetry` hook **coalesces** rapid bursts with a
100 ms throttle so React never re-renders per WS frame. High-frequency map
updates are driven imperatively from a `truthRef` via `requestAnimationFrame`
at 20–24 fps — see [frontend architecture](../architecture/frontend-architecture.md#performance-pattern-high-frequency-map-updates).
