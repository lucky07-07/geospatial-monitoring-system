FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        curl \
    && rm -rf /var/lib/apt/lists/*

COPY ingestion/requirements.txt /app/ingestion/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/ingestion/requirements.txt

COPY ingestion /app/ingestion

CMD ["python", "-m", "ingestion.runner"]
