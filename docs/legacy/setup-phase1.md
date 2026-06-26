# Setup Guide

## Prerequisites

- Docker Desktop 4.x (or Docker Engine + Compose v2)
- Node.js 20 LTS (for local frontend dev)
- Python 3.11 (for local backend dev)
- (Optional) `kubectl` + a local cluster (minikube / kind / k3d)
- (Optional) A free **Cesium Ion** token for the high-resolution basemap

## 1. Clone & configure

```bash
git clone <repo>
cd Project
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

## 2. Bring up the stack with Docker

```bash
docker compose up --build
```

First boot pulls images and bootstraps PostGIS (~2 min on a fresh machine).

## 3. Verify health

```bash
curl http://localhost:8000/api/v1/health | jq
```

Expected response:

```json
{
  "status": "healthy",
  "version": "0.1.0",
  "environment": "development",
  "components": [
    {"name": "database", "status": "up"},
    {"name": "kafka", "status": "up"},
    {"name": "websocket", "status": "up"}
  ]
}
```

Open http://localhost:3000 to see the dashboard.

## 4. Smoke-test Kafka end to end

In one terminal start the synthetic producer:

```bash
pip install -r streaming/requirements.txt
KAFKA_BOOTSTRAP_SERVERS=localhost:29092 \
  python -m streaming.producers.sample_satellite_producer
```

In another, watch the WebSocket channel using
[`wscat`](https://github.com/websockets/wscat):

```bash
wscat -c ws://localhost:8000/api/v1/ws/satellite
```

You should see `telemetry` messages flowing through.

## 5. Apply database migrations (optional)

```bash
cd backend
alembic revision --autogenerate -m "init"
alembic upgrade head
```

## 6. Kubernetes deployment

```bash
docker build -t geospatial/backend:0.1.0 -f docker/backend.Dockerfile .
docker build -t geospatial/frontend:0.1.0 -f docker/frontend.Dockerfile .
kubectl apply -k kubernetes/base
kubectl -n geospatial get pods -w
```
