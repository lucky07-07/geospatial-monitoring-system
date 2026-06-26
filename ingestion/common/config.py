import os
from dataclasses import dataclass


@dataclass(frozen=True)
class IngestionConfig:
    # Polling intervals (seconds)
    satellite_interval: int = int(os.environ.get("INGEST_SATELLITE_INTERVAL", "10"))
    # OpenSky anonymous rate limit is conservative; 60s is a safe default
    aircraft_interval: int = int(os.environ.get("INGEST_AIRCRAFT_INTERVAL", "60"))
    weather_interval: int = int(os.environ.get("INGEST_WEATHER_INTERVAL", "300"))

    # Upstream endpoints
    celestrak_url: str = os.environ.get(
        "CELESTRAK_URL",
        "https://celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=tle",
    )
    celestrak_group: str = os.environ.get("CELESTRAK_GROUP", "stations")
    satellite_max_count: int = int(os.environ.get("SATELLITE_MAX_COUNT", "40"))

    opensky_url: str = os.environ.get(
        "OPENSKY_URL", "https://opensky-network.org/api/states/all"
    )
    # Legacy basic-auth credentials (deprecated upstream but still honoured).
    opensky_username: str | None = os.environ.get("OPENSKY_USERNAME") or None
    opensky_password: str | None = os.environ.get("OPENSKY_PASSWORD") or None
    # Preferred: OpenSky OAuth2 client-credentials flow.
    opensky_client_id: str | None = os.environ.get("OPENSKY_CLIENT_ID") or None
    opensky_client_secret: str | None = os.environ.get("OPENSKY_CLIENT_SECRET") or None
    opensky_token_url: str = os.environ.get(
        "OPENSKY_TOKEN_URL",
        "https://auth.opensky-network.org/auth/realms/opensky-network/"
        "protocol/openid-connect/token",
    )
    aircraft_max_count: int = int(os.environ.get("AIRCRAFT_MAX_COUNT", "500"))
    # Optional bounding box: lamin,lomin,lamax,lomax
    opensky_bbox: str | None = os.environ.get("OPENSKY_BBOX") or None

    # Comma-separated list of "name:lat:lon" tuples
    weather_stations: str = os.environ.get(
        "WEATHER_STATIONS",
        "London:51.5074:-0.1278,"
        "New York:40.7128:-74.0060,"
        "Tokyo:35.6762:139.6503,"
        "Sydney:-33.8688:151.2093,"
        "Mumbai:19.0760:72.8777,"
        "Sao Paulo:-23.5505:-46.6333",
    )

    http_timeout_seconds: float = float(os.environ.get("INGEST_HTTP_TIMEOUT", "20"))


ingestion_config = IngestionConfig()
