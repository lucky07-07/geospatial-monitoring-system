#!/bin/sh
# -----------------------------------------------------------------------------
# Safely reset Spark Structured Streaming checkpoints.
#
#   docker exec geo-spark sh /app/analytics/scripts/reset_checkpoints.sh
#
# Use when:
#   - The structured-streaming offsets are stuck past the data you want to
#     replay (e.g. you switched ingestion to a new envelope shape and need
#     Spark to re-read from earliest).
#   - The checkpoint metadata was written by an incompatible Spark version.
#
# This script stops nothing on its own — operators should `docker compose
# restart spark` after running it so streams pick up the cleared state.
# -----------------------------------------------------------------------------
set -eu

CHECKPOINT_DIR="${SPARK_CHECKPOINT_DIR:-/tmp/spark-checkpoints}"

if [ ! -d "$CHECKPOINT_DIR" ]; then
    echo "[reset_checkpoints] no checkpoint dir at $CHECKPOINT_DIR — nothing to do"
    exit 0
fi

echo "[reset_checkpoints] BEFORE:"
ls -1 "$CHECKPOINT_DIR" 2>/dev/null || true

# We keep the parent dir + its permissions; only wipe the per-stream
# sub-directories so the volume mount continues to work after restart.
find "$CHECKPOINT_DIR" -mindepth 1 -maxdepth 1 -type d -exec rm -rf {} +

echo "[reset_checkpoints] AFTER:"
ls -1 "$CHECKPOINT_DIR" 2>/dev/null || true

echo "[reset_checkpoints] done — restart geo-spark to re-create streams:"
echo "  docker compose restart spark"
