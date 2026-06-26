"""Physics & statistical baselines — torch-free, fast, always available.

These power inference until trained deep models appear in the registry:
- orbital trajectory forecasting via SGP4 propagation (deterministic physics)
- conjunction-risk screening via pairwise future-distance
- orbital density forecasting via propagate-and-rebin
- statistical orbital-anomaly scoring (robust z-score on altitude/velocity)
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import numpy as np
from sgp4.api import Satrec, jday

EARTH_R_KM = 6378.137


# --------------------------------------------------------------------------
# coordinate helpers
# --------------------------------------------------------------------------
def _gmst_rad(t: datetime) -> float:
    jd = (
        367 * t.year
        - int((7 * (t.year + int((t.month + 9) / 12))) / 4)
        + int((275 * t.month) / 9)
        + t.day
        + 1721013.5
        + ((t.second + t.minute * 60 + t.hour * 3600) / 86400.0)
    )
    tc = (jd - 2451545.0) / 36525.0
    gmst = (
        280.46061837
        + 360.98564736629 * (jd - 2451545.0)
        + 0.000387933 * tc * tc
        - tc * tc * tc / 38710000.0
    )
    return math.radians(gmst % 360.0)


def eci_to_geodetic(x: float, y: float, z: float, t: datetime) -> tuple[float, float, float]:
    """TEME/ECI (km) -> (lat_deg, lon_deg, alt_km)."""
    g = _gmst_rad(t)
    xe = x * math.cos(g) + y * math.sin(g)
    ye = -x * math.sin(g) + y * math.cos(g)
    ze = z
    lon = math.degrees(math.atan2(ye, xe))
    if lon > 180:
        lon -= 360
    if lon < -180:
        lon += 360
    hyp = math.sqrt(xe * xe + ye * ye)
    lat = math.degrees(math.atan2(ze, hyp))
    alt = math.sqrt(xe * xe + ye * ye + ze * ze) - EARTH_R_KM
    return lat, lon, alt


def geo_to_ecef_km(lon: float, lat: float, alt_km: float) -> np.ndarray:
    r = EARTH_R_KM + alt_km
    lo, la = math.radians(lon), math.radians(lat)
    return np.array(
        [r * math.cos(la) * math.cos(lo), r * math.cos(la) * math.sin(lo), r * math.sin(la)]
    )


# --------------------------------------------------------------------------
# orbital trajectory forecasting (SGP4 physics baseline)
# --------------------------------------------------------------------------
def forecast_orbit(
    tle_line1: str,
    tle_line2: str,
    horizon_min: int,
    step_min: int,
    start: datetime | None = None,
) -> list[dict]:
    """Forward-propagate one satellite. Returns [{t_offset_min, lon, lat, alt_km, velocity_kms}]."""
    start = start or datetime.now(timezone.utc)
    try:
        sat = Satrec.twoline2rv(tle_line1, tle_line2)
    except Exception:
        return []
    path = []
    for offset in range(0, horizon_min + 1, step_min):
        when = start + timedelta(minutes=offset)
        jd, fr = jday(
            when.year, when.month, when.day,
            when.hour, when.minute, when.second + when.microsecond * 1e-6,
        )
        err, r, v = sat.sgp4(jd, fr)
        if err != 0:
            continue
        lat, lon, alt = eci_to_geodetic(r[0], r[1], r[2], when)
        path.append(
            {
                "t_offset_min": offset,
                "lon": round(lon, 4),
                "lat": round(lat, 4),
                "alt_km": round(alt, 2),
                "velocity_kms": round(math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2), 4),
            }
        )
    return path


# --------------------------------------------------------------------------
# conjunction-risk screening
# --------------------------------------------------------------------------
def screen_conjunctions(
    forecasts: dict[str, dict],
    threshold_km: float,
) -> list[dict]:
    """All-pairs future-distance screening across propagated trajectories.

    ``forecasts`` maps norad_id -> {"name", "path": [...]}. Returns conjunction
    events sorted by risk: time-to-closest-approach, min separation, risk score.
    """
    keys = list(forecasts.keys())
    # pre-compute ECEF tracks aligned by t_offset
    tracks: dict[str, list[tuple[int, np.ndarray]]] = {}
    for k in keys:
        pts = []
        for p in forecasts[k]["path"]:
            pts.append((p["t_offset_min"], geo_to_ecef_km(p["lon"], p["lat"], p["alt_km"])))
        tracks[k] = pts

    events = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = keys[i], keys[j]
            ta, tb = tracks[a], tracks[b]
            if not ta or not tb:
                continue
            tb_map = {t: vec for t, vec in tb}
            min_d = float("inf")
            tca = None
            for t, va in ta:
                vb = tb_map.get(t)
                if vb is None:
                    continue
                d = float(np.linalg.norm(va - vb))
                if d < min_d:
                    min_d = d
                    tca = t
            if min_d <= threshold_km and tca is not None:
                # risk: closer + sooner = higher
                proximity = max(0.0, 1.0 - min_d / threshold_km)
                imminence = max(0.0, 1.0 - tca / 90.0)
                risk = round(0.65 * proximity + 0.35 * imminence, 3)
                events.append(
                    {
                        "a": {"norad_id": int(a), "name": forecasts[a]["name"]},
                        "b": {"norad_id": int(b), "name": forecasts[b]["name"]},
                        "tca_minutes": tca,
                        "min_distance_km": round(min_d, 2),
                        "risk": risk,
                        "severity": "high" if risk > 0.66 else "medium" if risk > 0.33 else "low",
                    }
                )
    events.sort(key=lambda e: e["risk"], reverse=True)
    return events


# --------------------------------------------------------------------------
# orbital density forecasting (propagate-and-rebin baseline)
# --------------------------------------------------------------------------
def forecast_density(grid, forecasts: dict[str, dict], at_offset_min: int):
    """Density grid at a future offset by re-binning propagated positions."""
    points = []
    for f in forecasts.values():
        # nearest path point to the requested offset
        best = min(
            f["path"], key=lambda p: abs(p["t_offset_min"] - at_offset_min), default=None
        )
        if best is not None:
            points.append((best["lon"], best["lat"]))
    return grid.density(points)


# --------------------------------------------------------------------------
# statistical orbital-anomaly scoring
# --------------------------------------------------------------------------
# --------------------------------------------------------------------------
# aircraft trajectory dead-reckoning (physics baseline)
# --------------------------------------------------------------------------
def dead_reckon_aircraft(
    state: dict,
    horizon_min: int,
    step_min: int,
    start: datetime | None = None,
    stale_after_s: int = 180,
) -> list[dict]:
    """Forward-propagate one aircraft along its current track.

    state expects: icao24, callsign, lon, lat, alt_m, velocity_ms, heading_deg,
    on_ground, recorded_at (ISO string). Skipped (returns empty) when the
    aircraft is on-ground, stationary, stale, or missing required fields.
    """
    start = start or datetime.now(timezone.utc)
    if state.get("on_ground"):
        return []
    velocity = state.get("velocity_ms")
    heading = state.get("heading_deg")
    lon = state.get("lon")
    lat = state.get("lat")
    if velocity is None or heading is None or lon is None or lat is None:
        return []
    if velocity <= 1.0:
        return []

    # Skip if the latest fix is too old to extrapolate reliably.
    rec = state.get("recorded_at")
    if rec:
        try:
            rec_dt = datetime.fromisoformat(rec.replace("Z", "+00:00"))
            age = (start - rec_dt).total_seconds()
            if age > stale_after_s:
                return []
        except (TypeError, ValueError):
            pass

    path = []
    hdg_rad = math.radians(heading)
    sin_h, cos_h = math.sin(hdg_rad), math.cos(hdg_rad)
    cos_lat = max(0.2, math.cos(math.radians(lat)))
    for offset in range(0, horizon_min + 1, step_min):
        seconds = offset * 60.0
        dist_m = velocity * seconds
        d_lat = (dist_m * cos_h) / 111_320.0
        d_lon = (dist_m * sin_h) / (111_320.0 * cos_lat)
        path.append(
            {
                "t_offset_min": offset,
                "lon": round(lon + d_lon, 4),
                "lat": round(lat + d_lat, 4),
                "alt_m": round(float(state.get("alt_m") or 0.0), 1),
                "velocity_ms": round(float(velocity), 2),
            }
        )
    return path


def forecast_airspace_density(grid, states: list[dict], at_offset_min: int):
    """Future air-density grid baseline: dead-reckon every aircraft and re-bin."""
    points = []
    for s in states:
        path = dead_reckon_aircraft(s, at_offset_min, at_offset_min)
        if path:
            last = path[-1]
            points.append((last["lon"], last["lat"]))
        else:
            # on-ground / stale — still contributes to *current* footprint
            lon, lat = s.get("lon"), s.get("lat")
            if lon is not None and lat is not None:
                points.append((lon, lat))
    return grid.density(points)


def score_aircraft_anomalies(states: list[dict]) -> list[dict]:
    """Robust z-score over the airborne population on altitude/velocity/vrate."""
    airborne = [s for s in states if not s.get("on_ground")]
    if len(airborne) < 8:
        return []
    alt = np.array([s.get("alt_m") or 0.0 for s in airborne], dtype=float)
    vel = np.array([s.get("velocity_ms") or 0.0 for s in airborne], dtype=float)
    vrt = np.array([s.get("vertical_rate_ms") or 0.0 for s in airborne], dtype=float)

    def robust_z(x):
        med = np.median(x)
        mad = np.median(np.abs(x - med)) or 1.0
        return 0.6745 * (x - med) / mad

    za, zv, zvr = np.abs(robust_z(alt)), np.abs(robust_z(vel)), np.abs(robust_z(vrt))
    anomalies = []
    for i, s in enumerate(airborne):
        score = float(max(za[i], zv[i], zvr[i]))
        if score < 3.5:
            continue
        reasons = []
        if za[i] >= 3.5:
            reasons.append(f"altitude {alt[i]:.0f} m off-population")
        if zv[i] >= 3.5:
            reasons.append(f"speed {vel[i]:.0f} m/s off-population")
        if zvr[i] >= 3.5:
            reasons.append(f"vertical rate {vrt[i]:.1f} m/s unusual")
        anomalies.append(
            {
                "icao24": s.get("icao24"),
                "name": s.get("callsign") or s.get("icao24"),
                "score": round(min(score / 6.0, 1.0), 3),
                "reason": "; ".join(reasons),
                "severity": "high" if score > 6 else "medium",
            }
        )
    anomalies.sort(key=lambda a: a["score"], reverse=True)
    return anomalies


def score_orbital_anomalies(states: list[dict]) -> list[dict]:
    """Robust z-score on altitude/velocity vs the active population.

    A statistical stand-in for Isolation Forest until the trained detector
    exists. ``states`` items need: norad_id, name, altitude_km, velocity_kms.
    """
    if len(states) < 5:
        return []
    alt = np.array([s.get("altitude_km") or 0.0 for s in states], dtype=float)
    vel = np.array([s.get("velocity_kms") or 0.0 for s in states], dtype=float)

    def robust_z(x):
        med = np.median(x)
        mad = np.median(np.abs(x - med)) or 1.0
        return 0.6745 * (x - med) / mad

    za, zv = np.abs(robust_z(alt)), np.abs(robust_z(vel))
    anomalies = []
    for i, s in enumerate(states):
        score = float(max(za[i], zv[i]))
        if score < 3.5:
            continue
        reason = []
        if za[i] >= 3.5:
            reason.append(f"altitude {alt[i]:.0f} km off-population")
        if zv[i] >= 3.5:
            reason.append(f"velocity {vel[i]:.2f} km/s off-population")
        anomalies.append(
            {
                "norad_id": s.get("norad_id"),
                "name": s.get("name"),
                "score": round(min(score / 6.0, 1.0), 3),
                "reason": "; ".join(reason),
                "severity": "high" if score > 6 else "medium",
            }
        )
    anomalies.sort(key=lambda a: a["score"], reverse=True)
    return anomalies
