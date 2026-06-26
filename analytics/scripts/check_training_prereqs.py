"""Combined sanity check before running the XGBoost training script.

    docker exec geo-spark python /app/analytics/scripts/check_training_prereqs.py

Verifies:
  1. `analytics.stream_aggregates` exists and has enough rows.
  2. Required feature columns are present.
  3. The optional `xgboost.spark` import succeeds (GBT fallback otherwise).
  4. The MODEL_DIR is writable.

Exit code 0 = ready to train, 1 = blocked.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

try:
    import psycopg2  # type: ignore
except Exception:
    print("[prereqs] psycopg2 missing")
    sys.exit(2)


MIN_ROWS = int(os.environ.get("MIN_TRAIN_ROWS", "20"))
MODEL_DIR = Path(os.environ.get("MODEL_DIR", "/app/analytics/models"))
REQUIRED_COLS = {
    "event_count",
    "avg_altitude_m",
    "max_altitude_m",
    "avg_velocity",
    "distinct_keys",
    "domain",
}


def main() -> int:
    print("[prereqs] checking training prerequisites…")
    ok = True

    # 1 & 2 — table + columns + row count
    try:
        conn = psycopg2.connect(
            host=os.environ.get("POSTGRES_HOST", "postgres"),
            port=os.environ.get("POSTGRES_PORT", "5432"),
            dbname=os.environ.get("POSTGRES_DB", "geospatial"),
            user=os.environ.get("POSTGRES_USER", "geo_admin"),
            password=os.environ.get("POSTGRES_PASSWORD", "geo_secret"),
        )
        cur = conn.cursor()
        cur.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_schema='analytics' AND table_name='stream_aggregates'"
        )
        cols = {r[0] for r in cur.fetchall()}
        missing = REQUIRED_COLS - cols
        if missing:
            print(f"[prereqs] FAIL: missing columns {missing}")
            ok = False
        else:
            print(f"[prereqs] OK: all {len(REQUIRED_COLS)} feature columns present")
        cur.execute("SELECT COUNT(*) FROM analytics.stream_aggregates")
        rows = cur.fetchone()[0]
        if rows < MIN_ROWS:
            print(f"[prereqs] FAIL: only {rows} rows in stream_aggregates (need {MIN_ROWS})")
            ok = False
        else:
            print(f"[prereqs] OK: stream_aggregates has {rows} rows (min {MIN_ROWS})")
        cur.close()
        conn.close()
    except Exception as exc:
        print(f"[prereqs] FAIL: postgres check error: {exc}")
        ok = False

    # 3 — xgboost.spark optional
    try:
        from xgboost.spark import SparkXGBRegressor  # noqa: F401
        print("[prereqs] OK: xgboost.spark importable — XGBoost-Spark path")
    except Exception as exc:
        print(f"[prereqs] WARN: xgboost.spark unavailable, will use GBT fallback ({exc})")

    # 4 — model dir writable
    try:
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        testfile = MODEL_DIR / ".write_test"
        testfile.write_text("ok")
        testfile.unlink()
        print(f"[prereqs] OK: MODEL_DIR writable: {MODEL_DIR}")
    except Exception as exc:
        print(f"[prereqs] FAIL: MODEL_DIR not writable {MODEL_DIR}: {exc}")
        ok = False

    print("[prereqs] " + ("READY" if ok else "NOT READY"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
