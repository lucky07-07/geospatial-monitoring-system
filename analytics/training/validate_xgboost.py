"""Reload the saved Spark pipeline and re-validate on a fresh slice.

Useful for:
    - regenerating plots / metrics after the model directory has been
      copied to a fresh environment (viva machine, report pipeline);
    - verifying the saved model still behaves on the latest
      `analytics.stream_aggregates` rows without retraining.

Writes back `validation_report.json` and regenerates the four plots in
`analytics/models/plots/`.

Run inside the geo-spark container:

    docker exec geo-spark python /app/analytics/training/validate_xgboost.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from pyspark.ml import PipelineModel
from pyspark.ml.evaluation import RegressionEvaluator

from analytics.spark_jobs.common import (
    JDBC_URL,
    POSTGRES_PASSWORD,
    POSTGRES_USER,
    get_spark,
)
from analytics.training.plots import (
    plot_predicted_vs_actual,
    plot_residuals,
    plot_risk_distribution,
)
from analytics.training.risk_target import add_risk_target, normalise_risk


MODEL_DIR = Path(os.environ.get("MODEL_DIR", "/app/analytics/models"))
SOURCE_TABLE = os.environ.get("XGB_SOURCE_TABLE", "analytics.stream_aggregates")


def main() -> int:
    model_path = MODEL_DIR / "xgb_risk_model"
    if not model_path.exists():
        print(f"[validate] no model at {model_path} — run train first")
        return 2

    spark = get_spark("geo-spark-xgb-validate")
    try:
        df = (
            spark.read.format("jdbc")
            .option("url", JDBC_URL)
            .option("dbtable", SOURCE_TABLE)
            .option("user", POSTGRES_USER)
            .option("password", POSTGRES_PASSWORD)
            .option("driver", "org.postgresql.Driver")
            .load()
        )
        n = df.count()
        print(f"[validate] reloaded {n} rows from {SOURCE_TABLE}")
        if n < 10:
            print("[validate] not enough rows to validate yet")
            return 2

        enriched = normalise_risk(add_risk_target(df.fillna(0.0)))
        # Take a fresh held-out 25 % slice — different seed from training.
        eval_df = enriched.randomSplit([0.75, 0.25], seed=99)[1]

        model = PipelineModel.load(str(model_path))
        preds = (
            model.transform(eval_df)
            .select("risk_score", "prediction", "domain")
            .cache()
        )

        ev = RegressionEvaluator(labelCol="risk_score", predictionCol="prediction")
        rmse = ev.evaluate(preds, {ev.metricName: "rmse"})
        mae = ev.evaluate(preds, {ev.metricName: "mae"})
        r2 = ev.evaluate(preds, {ev.metricName: "r2"})
        print(f"[validate] reloaded RMSE={rmse:.4f}  MAE={mae:.4f}  R2={r2:.4f}")

        preds_pd = preds.toPandas()
        plots_dir = MODEL_DIR / "plots"
        plot_predicted_vs_actual(preds_pd, plots_dir / "predicted_vs_actual.png")
        plot_residuals(preds_pd, plots_dir / "residual_distribution.png")
        plot_risk_distribution(preds_pd, plots_dir / "risk_distribution.png")

        report = {
            "status": "ok",
            "rerun_at": datetime.now(timezone.utc).isoformat(),
            "metrics": {"rmse": float(rmse), "mae": float(mae), "r2": float(r2)},
            "samples": int(preds.count()),
            "source_table": SOURCE_TABLE,
        }
        (MODEL_DIR / "validation_report.json").write_text(json.dumps(report, indent=2))
        return 0

    finally:
        try:
            spark.stop()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
