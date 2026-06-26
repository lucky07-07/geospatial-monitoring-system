"""ML inference service — near-real-time predictive intelligence.

Consumes live telemetry from Kafka, maintains current entity state, and every
``ML_INFERENCE_INTERVAL`` seconds runs the predictors and publishes prediction
documents to the ``geo.predictions.*`` topics. Training is fully decoupled —
this service only ever *reads* registry weights.
"""
from __future__ import annotations

import asyncio
import json
import logging
import signal
from datetime import datetime, timezone

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from aiokafka.errors import KafkaConnectionError
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from ml.common.db import ensure_ml_schema, save_prediction_log
from ml.common.registry import model_registry
from ml.config import ml_config
from ml.inference.aircraft import AircraftPredictor
from ml.inference.satellite import SatellitePredictor

logger = logging.getLogger("ml.inference.service")


def _deserialize(raw: bytes):
    if raw is None:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def _serialize(value) -> bytes:
    return json.dumps(value, default=str).encode("utf-8")


class InferenceService:
    def __init__(self) -> None:
        self.satellite_state: dict[str, dict] = {}
        self.aircraft_state: dict[str, dict] = {}
        self.satellite_predictor = SatellitePredictor()
        self.aircraft_predictor = AircraftPredictor()
        self._consumer: AIOKafkaConsumer | None = None
        self._producer: AIOKafkaProducer | None = None
        self._stop = asyncio.Event()

    # ----- kafka lifecycle -----
    async def _start_kafka(self) -> None:
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(10),
            wait=wait_exponential(multiplier=1, min=1, max=15),
            retry=retry_if_exception_type(KafkaConnectionError),
            reraise=True,
        ):
            with attempt:
                self._consumer = AIOKafkaConsumer(
                    ml_config.topic_satellite,
                    ml_config.topic_aircraft,
                    bootstrap_servers=ml_config.kafka_bootstrap_servers,
                    client_id=ml_config.kafka_client_id,
                    group_id=ml_config.kafka_group_id,
                    value_deserializer=_deserialize,
                    auto_offset_reset="latest",
                    enable_auto_commit=True,
                )
                self._producer = AIOKafkaProducer(
                    bootstrap_servers=ml_config.kafka_bootstrap_servers,
                    client_id=ml_config.kafka_client_id + "-producer",
                    value_serializer=_serialize,
                    key_serializer=lambda k: k.encode("utf-8") if k else None,
                    acks="all",
                    enable_idempotence=True,
                )
                await self._consumer.start()
                await self._producer.start()
                logger.info(
                    "kafka_ready bootstrap=%s", ml_config.kafka_bootstrap_servers
                )

    async def _stop_kafka(self) -> None:
        if self._consumer:
            await self._consumer.stop()
        if self._producer:
            await self._producer.stop()

    # ----- telemetry ingestion (current-state tracking) -----
    async def _consume_loop(self) -> None:
        assert self._consumer is not None
        async for msg in self._consumer:
            env = msg.value
            if not isinstance(env, dict):
                continue
            if msg.topic == ml_config.topic_satellite:
                self._ingest_satellite(env)
            elif msg.topic == ml_config.topic_aircraft:
                self._ingest_aircraft(env)

    def _ingest_satellite(self, env: dict) -> None:
        payload = env.get("payload") or {}
        norad = payload.get("norad_id")
        if norad is None:
            return
        self.satellite_state[str(norad)] = {
            "norad_id": norad,
            "name": payload.get("name"),
            "tle": payload.get("tle"),
            "altitude_km": payload.get("altitude_km"),
            "velocity_kms": payload.get("velocity_kms"),
            "position": env.get("position"),
            "recorded_at": env.get("recorded_at"),
        }

    def _ingest_aircraft(self, env: dict) -> None:
        payload = env.get("payload") or {}
        icao = payload.get("icao24")
        pos = env.get("position") or {}
        if not icao or pos.get("longitude") is None or pos.get("latitude") is None:
            return
        self.aircraft_state[str(icao)] = {
            "icao24": icao,
            "callsign": payload.get("callsign"),
            "origin_country": payload.get("origin_country"),
            "lon": pos.get("longitude"),
            "lat": pos.get("latitude"),
            "alt_m": pos.get("altitude_m"),
            "velocity_ms": payload.get("velocity_ms"),
            "heading_deg": payload.get("heading_deg"),
            "vertical_rate_ms": payload.get("vertical_rate_ms"),
            "on_ground": bool(payload.get("on_ground")),
            "recorded_at": env.get("recorded_at"),
        }

    # ----- inference loop -----
    async def _inference_loop(self) -> None:
        assert self._producer is not None
        # let some telemetry accumulate before the first run
        await asyncio.sleep(min(ml_config.inference_interval_s, 10))
        loop = asyncio.get_running_loop()
        while not self._stop.is_set():
            # --- satellite ---
            try:
                sat_states = list(self.satellite_state.values())
                if sat_states:
                    doc = await loop.run_in_executor(
                        None, self.satellite_predictor.predict, sat_states
                    )
                    await self._producer.send_and_wait(
                        ml_config.topic_pred_satellite, value=doc, key="satellite",
                    )
                    self._log_prediction(doc, "satellite")
                    logger.info(
                        "satellite_prediction_published satellites=%d forecasts=%d "
                        "conjunctions=%d anomalies=%d models=%s",
                        doc["counts"]["satellites"],
                        doc["counts"]["forecasts"],
                        doc["counts"]["conjunctions"],
                        doc["counts"]["anomalies"],
                        doc["model"],
                    )
                else:
                    logger.info("satellite_inference_skipped no_state_yet")
            except Exception as exc:  # noqa: BLE001
                logger.exception("satellite_inference_failed err=%s", exc)

            # --- aircraft ---
            try:
                ac_states = list(self.aircraft_state.values())
                if ac_states:
                    doc = await loop.run_in_executor(
                        None, self.aircraft_predictor.predict, ac_states
                    )
                    await self._producer.send_and_wait(
                        ml_config.topic_pred_aircraft, value=doc, key="aircraft",
                    )
                    self._log_prediction(doc, "aircraft")
                    logger.info(
                        "aircraft_prediction_published aircraft=%d forecasts=%d "
                        "anomalies=%d on_ground=%d models=%s",
                        doc["counts"]["aircraft"],
                        doc["counts"]["forecasts"],
                        doc["counts"]["anomalies"],
                        doc["counts"]["on_ground"],
                        doc["model"],
                    )
                else:
                    logger.info("aircraft_inference_skipped no_state_yet")
            except Exception as exc:  # noqa: BLE001
                logger.exception("aircraft_inference_failed err=%s", exc)

            try:
                await asyncio.wait_for(
                    self._stop.wait(), timeout=ml_config.inference_interval_s
                )
            except asyncio.TimeoutError:
                pass

    @staticmethod
    def _log_prediction(doc: dict, domain: str) -> None:
        # persist a compact record (drop the heavy forecast paths)
        try:
            compact = {
                "model": doc.get("model"),
                "counts": doc.get("counts"),
                "conjunctions": (doc.get("conjunctions") or [])[:10],
                "anomalies": (doc.get("anomalies") or [])[:10],
                "density_peak": {
                    "current": doc.get("density", {}).get("peak_current"),
                    "predicted": doc.get("density", {}).get("peak_predicted"),
                },
            }
            save_prediction_log(domain, "summary", doc["generated_at"], compact)
        except Exception as exc:  # noqa: BLE001
            logger.warning("prediction_log_failed domain=%s err=%s", domain, exc)

    # ----- orchestration -----
    async def run(self) -> None:
        logger.info(
            "inference_service_starting interval=%ss horizon=%smin registry=%s",
            ml_config.inference_interval_s,
            ml_config.forecast_horizon_min,
            model_registry.status() or "baselines-only",
        )
        try:
            ensure_ml_schema()
        except Exception as exc:  # noqa: BLE001
            logger.warning("ml_schema_init_failed err=%s", exc)

        await self._start_kafka()

        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            try:
                loop.add_signal_handler(sig, self._stop.set)
            except NotImplementedError:
                pass

        consume_task = asyncio.create_task(self._consume_loop(), name="consume")
        infer_task = asyncio.create_task(self._inference_loop(), name="infer")

        await self._stop.wait()
        consume_task.cancel()
        infer_task.cancel()
        await asyncio.gather(consume_task, infer_task, return_exceptions=True)
        await self._stop_kafka()
        logger.info("inference_service_stopped")


async def main() -> None:
    logging.basicConfig(
        level=ml_config.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    await InferenceService().run()


if __name__ == "__main__":
    asyncio.run(main())
