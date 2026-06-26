"""ML service configuration (environment-driven)."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class MLConfig:
    # Kafka
    kafka_bootstrap_servers: str = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
    kafka_client_id: str = os.environ.get("ML_KAFKA_CLIENT_ID", "geo-ml")
    kafka_group_id: str = os.environ.get("ML_KAFKA_GROUP_ID", "geo-ml-consumers")
    topic_satellite: str = os.environ.get("KAFKA_TOPIC_SATELLITE", "geo.satellite.telemetry")
    topic_aircraft: str = os.environ.get("KAFKA_TOPIC_AIRCRAFT", "geo.aircraft.telemetry")
    topic_weather: str = os.environ.get("KAFKA_TOPIC_WEATHER", "geo.weather.observations")
    topic_pred_satellite: str = os.environ.get(
        "KAFKA_TOPIC_PRED_SATELLITE", "geo.predictions.satellite"
    )
    topic_pred_aircraft: str = os.environ.get(
        "KAFKA_TOPIC_PRED_AIRCRAFT", "geo.predictions.aircraft"
    )

    # PostGIS (history / feature extraction / training data)
    postgres_host: str = os.environ.get("POSTGRES_HOST", "postgres")
    postgres_port: int = int(os.environ.get("POSTGRES_PORT", "5432"))
    postgres_user: str = os.environ.get("POSTGRES_USER", "geo_admin")
    postgres_password: str = os.environ.get("POSTGRES_PASSWORD", "geo_secret")
    postgres_db: str = os.environ.get("POSTGRES_DB", "geospatial")

    # Inference loop
    inference_interval_s: int = int(os.environ.get("ML_INFERENCE_INTERVAL", "20"))
    forecast_horizon_min: int = int(os.environ.get("ML_FORECAST_HORIZON_MIN", "90"))
    forecast_step_min: int = int(os.environ.get("ML_FORECAST_STEP_MIN", "5"))

    # Spatial density grid
    grid_resolution_deg: float = float(os.environ.get("ML_GRID_RESOLUTION_DEG", "15"))

    # Conjunction screening
    conjunction_threshold_km: float = float(
        os.environ.get("ML_CONJUNCTION_THRESHOLD_KM", "30")
    )

    # Model registry (shared volume — trained weights auto-upgrade inference)
    registry_dir: str = os.environ.get("ML_REGISTRY_DIR", "/app/ml/registry")

    # Feature materialisation
    feature_lookback_hours: int = int(os.environ.get("ML_FEATURE_LOOKBACK_HOURS", "24"))

    log_level: str = os.environ.get("LOG_LEVEL", "INFO")

    @property
    def dsn(self) -> str:
        return (
            f"host={self.postgres_host} port={self.postgres_port} "
            f"dbname={self.postgres_db} user={self.postgres_user} "
            f"password={self.postgres_password}"
        )


ml_config = MLConfig()
