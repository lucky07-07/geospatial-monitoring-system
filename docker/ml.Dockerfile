FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY ml/requirements.txt /app/ml/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/ml/requirements.txt

COPY ml /app/ml

# Inference service: physics/statistical baselines, auto-upgrades to trained
# weights if present in the mounted registry volume.
CMD ["python", "-m", "ml.inference.service"]
