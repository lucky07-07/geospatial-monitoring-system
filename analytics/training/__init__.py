"""Spark MLlib + XGBoost-Spark training/validation for operational risk.

A modular, file-local pipeline that consumes the already-populated
`analytics.stream_aggregates` PostGIS table (written by the streaming
job) and produces a saveable XGBoost regressor + validation artifacts.

Lives entirely inside the geo-spark container; the PyTorch (geo-ml)
inference path is untouched.
"""
