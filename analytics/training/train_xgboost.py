"""End-to-end Spark MLlib + XGBoost-Spark training over `analytics.stream_aggregates`.

Pipeline:
    1. Load all rows from PostGIS via Spark JDBC.
    2. Impute nulls, generate a continuous risk target.
    3. Spark MLlib feature pipeline:
            StringIndexer(domain) →
            VectorAssembler(features + domain_idx) →
            StandardScaler(withMean, withStd)
    4. Regressor — `xgboost.spark.SparkXGBRegressor` preferred,
       `pyspark.ml.regression.GBTRegressor` fallback if the JVM/Python
       bridge is unavailable. Public API is identical either way.
    5. Evaluate on the 20 % test split — RMSE / MAE / R².
    6. Persist model + metrics + feature importance + sample predictions
       + four publication-quality PNGs in `analytics/models/`.

Run inside the geo-spark container:

    docker exec geo-spark python /app/analytics/training/train_xgboost.py
    # or (production):
    docker exec geo-spark spark-submit --master local[*] \
        /app/analytics/training/train_xgboost.py

Tunables via env (sensible defaults for a laptop-class deployment):
    XGB_MAX_DEPTH       (default 5)
    XGB_N_ESTIMATORS    (default 120)
    XGB_LR              (default 0.10)
    XGB_NUM_WORKERS     (default 1)
    XGB_SUBSAMPLE       (default 0.85)
    MIN_TRAIN_ROWS      (default 20)
    MODEL_DIR           (default /app/analytics/models)
"""
from __future__ import annotations

import json
import os
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

from pyspark.ml import Pipeline
from pyspark.ml.evaluation import RegressionEvaluator
from pyspark.ml.feature import StandardScaler, StringIndexer, VectorAssembler
from pyspark.ml.regression import GBTRegressor

from analytics.spark_jobs.common import (
    JDBC_URL,
    POSTGRES_PASSWORD,
    POSTGRES_USER,
    get_spark,
)
from analytics.training.plots import (
    plot_feature_importance,
    plot_predicted_vs_actual,
    plot_residuals,
    plot_risk_distribution,
)
from analytics.training.risk_target import add_risk_target, normalise_risk


MODEL_DIR = Path(os.environ.get("MODEL_DIR", "/app/analytics/models"))
SOURCE_TABLE = os.environ.get("XGB_SOURCE_TABLE", "analytics.stream_aggregates")
FEATURE_COLS = [
    "event_count",
    "avg_altitude_m",
    "max_altitude_m",
    "avg_velocity",
    "distinct_keys",
]
MIN_TRAIN_ROWS = int(os.environ.get("MIN_TRAIN_ROWS", "20"))


def _try_xgb_regressor():
    """Return SparkXGBRegressor class if xgboost-spark is importable, else None."""
    try:
        from xgboost.spark import SparkXGBRegressor  # type: ignore

        return SparkXGBRegressor
    except Exception:
        return None


def _read_aggregates(spark):
    return (
        spark.read.format("jdbc")
        .option("url", JDBC_URL)
        .option("dbtable", SOURCE_TABLE)
        .option("user", POSTGRES_USER)
        .option("password", POSTGRES_PASSWORD)
        .option("driver", "org.postgresql.Driver")
        .load()
    )


def _extract_feature_importance(model, feature_names: list[str]) -> list[dict]:
    """Pull the importances vector from the last stage in a portable way."""
    last = model.stages[-1]
    importances = None
    try:
        if hasattr(last, "featureImportances"):  # Spark GBT
            importances = list(last.featureImportances.toArray())
        else:
            # SparkXGBRegressor exposes the booster via .get_booster().
            booster = last.get_booster() if hasattr(last, "get_booster") else None
            if booster is not None:
                score = booster.get_score(importance_type="gain")
                # XGBoost names features as f0, f1, … in vector order.
                importances = [score.get(f"f{i}", 0.0) for i in range(len(feature_names))]
    except Exception as exc:
        print(f"[train] feature importance extraction failed: {exc}")
        importances = None

    if importances is None:
        return []
    total = sum(importances) or 1.0
    items = [
        {"name": n, "importance": float(v), "importance_norm": float(v) / total}
        for n, v in zip(feature_names, importances)
    ]
    items.sort(key=lambda x: x["importance"], reverse=True)
    return items


def main() -> int:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    (MODEL_DIR / "plots").mkdir(parents=True, exist_ok=True)

    started = datetime.now(timezone.utc)
    print(f"[train] start {started.isoformat()} → {MODEL_DIR}")

    spark = get_spark("geo-spark-xgb-train")

    try:
        raw = _read_aggregates(spark)
        n_total = raw.count()
        print(f"[train] loaded {n_total} rows from {SOURCE_TABLE}")
        if n_total < MIN_TRAIN_ROWS:
            msg = f"insufficient rows ({n_total}) — need >= {MIN_TRAIN_ROWS}"
            print(f"[train] aborting: {msg}")
            (MODEL_DIR / "validation_report.json").write_text(
                json.dumps({"status": "insufficient_data", "rows": int(n_total),
                            "min_required": MIN_TRAIN_ROWS,
                            "checked_at": started.isoformat()}, indent=2)
            )
            return 2

        fills = {c: 0.0 for c in FEATURE_COLS}
        cleaned = raw.fillna(fills)

        with_target = normalise_risk(add_risk_target(cleaned))

        train_df, test_df = with_target.randomSplit([0.8, 0.2], seed=42)
        train_df = train_df.cache()
        test_df = test_df.cache()
        n_train, n_test = train_df.count(), test_df.count()
        print(f"[train] split train={n_train} test={n_test}")

        # ----- Spark MLlib feature pipeline -----
        domain_idx = StringIndexer(
            inputCol="domain", outputCol="domain_idx", handleInvalid="keep",
        )
        assembler = VectorAssembler(
            inputCols=FEATURE_COLS + ["domain_idx"],
            outputCol="features_raw",
            handleInvalid="keep",
        )
        scaler = StandardScaler(
            inputCol="features_raw", outputCol="features",
            withMean=True, withStd=True,
        )

        # ----- Regressor (XGBoost-Spark preferred, GBT fallback) -----
        SparkXGBRegressor = _try_xgb_regressor()
        if SparkXGBRegressor is not None:
            reg = SparkXGBRegressor(
                features_col="features",
                label_col="risk_score",
                max_depth=int(os.environ.get("XGB_MAX_DEPTH", "5")),
                n_estimators=int(os.environ.get("XGB_N_ESTIMATORS", "120")),
                learning_rate=float(os.environ.get("XGB_LR", "0.1")),
                subsample=float(os.environ.get("XGB_SUBSAMPLE", "0.85")),
                num_workers=int(os.environ.get("XGB_NUM_WORKERS", "1")),
                verbosity=0,
            )
            model_kind = "xgboost-spark"
        else:
            print("[train] xgboost.spark not importable — falling back to Spark GBT")
            reg = GBTRegressor(
                featuresCol="features",
                labelCol="risk_score",
                maxIter=int(os.environ.get("XGB_N_ESTIMATORS", "120")),
                maxDepth=int(os.environ.get("XGB_MAX_DEPTH", "5")),
                stepSize=float(os.environ.get("XGB_LR", "0.1")),
                seed=42,
            )
            model_kind = "spark-gbt"

        pipeline = Pipeline(stages=[domain_idx, assembler, scaler, reg])
        print(f"[train] fitting {model_kind}…")
        model = pipeline.fit(train_df)

        # ----- Evaluation -----
        preds = (
            model.transform(test_df)
            .select("risk_score", "prediction", "domain", *FEATURE_COLS)
            .cache()
        )
        ev = RegressionEvaluator(labelCol="risk_score", predictionCol="prediction")
        rmse = ev.evaluate(preds, {ev.metricName: "rmse"})
        mae = ev.evaluate(preds, {ev.metricName: "mae"})
        r2 = ev.evaluate(preds, {ev.metricName: "r2"})
        print(f"[train] {model_kind} · RMSE={rmse:.4f}  MAE={mae:.4f}  R2={r2:.4f}")

        # Materialise to pandas for plotting + CSV exports.
        preds_pd = preds.toPandas()

        feature_names = FEATURE_COLS + ["domain_idx"]
        fi = _extract_feature_importance(model, feature_names)

        # ----- Persist artifacts -----
        plots_dir = MODEL_DIR / "plots"
        plot_predicted_vs_actual(preds_pd, plots_dir / "predicted_vs_actual.png")
        plot_residuals(preds_pd, plots_dir / "residual_distribution.png")
        if fi:
            plot_feature_importance(fi, plots_dir / "feature_importance.png")
        plot_risk_distribution(preds_pd, plots_dir / "risk_distribution.png")

        model.write().overwrite().save(str(MODEL_DIR / "xgb_risk_model"))

        metrics = {
            "rmse": float(rmse), "mae": float(mae), "r2": float(r2),
            "n_total": int(n_total), "n_train": int(n_train), "n_test": int(n_test),
            "model_kind": model_kind,
        }
        (MODEL_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))

        import pandas as pd  # local import to keep cold-start lean

        if fi:
            pd.DataFrame(fi).to_csv(MODEL_DIR / "feature_importance.csv", index=False)
        preds_pd.head(50).to_csv(MODEL_DIR / "sample_predictions.csv", index=False)

        finished = datetime.now(timezone.utc)
        metadata = {
            "trained_at": started.isoformat(),
            "finished_at": finished.isoformat(),
            "duration_s": (finished - started).total_seconds(),
            "source_table": SOURCE_TABLE,
            "feature_cols": FEATURE_COLS,
            "model_kind": model_kind,
            "metrics": metrics,
            "top_features": fi[:5],
            "hyperparameters": {
                "max_depth": int(os.environ.get("XGB_MAX_DEPTH", "5")),
                "n_estimators": int(os.environ.get("XGB_N_ESTIMATORS", "120")),
                "learning_rate": float(os.environ.get("XGB_LR", "0.1")),
                "subsample": float(os.environ.get("XGB_SUBSAMPLE", "0.85")),
                "num_workers": int(os.environ.get("XGB_NUM_WORKERS", "1")),
            },
        }
        (MODEL_DIR / "model_metadata.json").write_text(json.dumps(metadata, indent=2))

        validation_report = {
            "status": "ok",
            "samples_total": int(n_total),
            "samples_train": int(n_train),
            "samples_test": int(n_test),
            "metrics": metrics,
            "top_features": fi[:5],
            "plots": [
                "plots/predicted_vs_actual.png",
                "plots/residual_distribution.png",
                "plots/feature_importance.png",
                "plots/risk_distribution.png",
            ],
            "generated_at": finished.isoformat(),
        }
        (MODEL_DIR / "validation_report.json").write_text(json.dumps(validation_report, indent=2))

        print(f"[train] saved artifacts to {MODEL_DIR}")
        return 0

    except Exception as exc:
        print(f"[train] FAILED: {exc}")
        traceback.print_exc()
        (MODEL_DIR / "validation_report.json").write_text(
            json.dumps({"status": "error", "error": str(exc)[:500],
                        "failed_at": datetime.now(timezone.utc).isoformat()}, indent=2)
        )
        return 1
    finally:
        try:
            spark.stop()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
