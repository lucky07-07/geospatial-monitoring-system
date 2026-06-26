"""Count rows in every `analytics.*` table — confirms Spark is writing.

    docker exec geo-spark python /app/analytics/scripts/check_postgres.py
"""
from __future__ import annotations

import os
import sys

try:
    import psycopg2  # type: ignore
except Exception as exc:  # pragma: no cover
    print(f"[check_postgres] psycopg2 not importable: {exc}")
    sys.exit(2)


TABLES = [
    "analytics.stream_aggregates",
    "analytics.congestion_hotspots",
    "analytics.anomaly_scores",
    "analytics.risk_predictions",
    "analytics.spark_job_runs",
]


def main() -> int:
    conn = psycopg2.connect(
        host=os.environ.get("POSTGRES_HOST", "postgres"),
        port=os.environ.get("POSTGRES_PORT", "5432"),
        dbname=os.environ.get("POSTGRES_DB", "geospatial"),
        user=os.environ.get("POSTGRES_USER", "geo_admin"),
        password=os.environ.get("POSTGRES_PASSWORD", "geo_secret"),
    )
    cur = conn.cursor()
    ok = True
    print("[check_postgres] analytics.* row counts:")
    for t in TABLES:
        try:
            cur.execute(f"SELECT COUNT(*) FROM {t}")
            n = cur.fetchone()[0]
            cur.execute(
                f"SELECT MAX(inserted_at) FROM {t}"
                if t != "analytics.spark_job_runs"
                else f"SELECT MAX(finished_at) FROM {t}"
            )
            last = cur.fetchone()[0]
            print(f"  {t:<40s} rows={n:<8d} last={last}")
            if n == 0 and t == "analytics.stream_aggregates":
                ok = False
        except Exception as exc:
            print(f"  {t:<40s} ERROR={exc}")
            ok = False
            conn.rollback()
    cur.close()
    conn.close()
    if not ok:
        print(
            "[check_postgres] analytics.stream_aggregates is empty — see "
            "docs/operations/spark-troubleshooting.md."
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
