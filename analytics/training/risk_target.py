"""Synthetic continuous operational risk score generator.

XGBoost needs a supervised target. Because the platform does not yet log
ground-truth incidents, we manufacture a realistic operational risk score
from the streaming features themselves — a weighted z-score blend modulated
by a domain prior. This makes the supervised problem learnable while still
exercising every feature.

Recipe (per micro-batch row):

    z_ec  = z-score(event_count)
    z_dk  = z-score(distinct_keys)
    z_av  = z-score(avg_velocity)        # null → 0 before z-scoring
    raw   = 0.55*z_ec + 0.25*z_dk + 0.20*z_av
    risk  = raw * domain_weight[domain]
    risk  ← min-max normalised into [0, 1] across the dataset

Domain priors (kept obvious — aircraft congestion ≫ weather observation):

    aircraft   → 1.20
    satellite  → 1.00
    weather    → 0.70

This is intentionally a *synthetic* target — the model learns the relative
mixing weights and the domain-dependent bias. The "academic proof-of-
concept" framing in the spec is honoured: the regressor reproduces the
weighting from features alone, which is precisely what its feature
importances should reveal at validation time.
"""
from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


DOMAIN_WEIGHT: dict[str, float] = {
    "aircraft": 1.20,
    "satellite": 1.00,
    "weather": 0.70,
}


def add_risk_target(df: DataFrame) -> DataFrame:
    """Append a continuous `risk_score` column based on streaming features."""
    stats = df.agg(
        F.avg("event_count").alias("ec_m"),
        F.stddev("event_count").alias("ec_s"),
        F.avg("distinct_keys").alias("dk_m"),
        F.stddev("distinct_keys").alias("dk_s"),
        F.avg(F.coalesce(F.col("avg_velocity"), F.lit(0.0))).alias("av_m"),
        F.stddev(F.coalesce(F.col("avg_velocity"), F.lit(0.0))).alias("av_s"),
    ).collect()[0]

    ec_m = stats["ec_m"] or 0.0
    ec_s = stats["ec_s"] or 1.0
    dk_m = stats["dk_m"] or 0.0
    dk_s = stats["dk_s"] or 1.0
    av_m = stats["av_m"] or 0.0
    av_s = stats["av_s"] or 1.0

    weight_map = F.create_map(*[
        x for k, v in DOMAIN_WEIGHT.items() for x in (F.lit(k), F.lit(v))
    ])

    return (
        df
        .withColumn("_z_ec", (F.col("event_count") - F.lit(ec_m)) / F.lit(ec_s))
        .withColumn("_z_dk", (F.col("distinct_keys") - F.lit(dk_m)) / F.lit(dk_s))
        .withColumn(
            "_z_av",
            (F.coalesce(F.col("avg_velocity"), F.lit(0.0)) - F.lit(av_m)) / F.lit(av_s),
        )
        .withColumn(
            "_raw_risk",
            0.55 * F.col("_z_ec") + 0.25 * F.col("_z_dk") + 0.20 * F.col("_z_av"),
        )
        .withColumn("_dom_w", F.coalesce(weight_map[F.col("domain")], F.lit(1.0)))
        .withColumn("risk_score", F.col("_raw_risk") * F.col("_dom_w"))
        .drop("_z_ec", "_z_dk", "_z_av", "_raw_risk", "_dom_w")
    )


def normalise_risk(df: DataFrame, col: str = "risk_score") -> DataFrame:
    """Min-max scale `col` into [0, 1] across the dataset."""
    row = df.agg(F.min(col).alias("lo"), F.max(col).alias("hi")).collect()[0]
    lo = row["lo"] if row["lo"] is not None else 0.0
    hi = row["hi"] if row["hi"] is not None else 1.0
    span = (hi - lo) or 1.0
    return df.withColumn(col, (F.col(col) - F.lit(lo)) / F.lit(span))
