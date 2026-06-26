# Kubernetes Manifests

Lightweight base manifests for deploying the platform onto any K8s cluster
(minikube, kind, k3d, EKS, GKE). Phase 1 ships the single-replica reference
deployment; Phase 2+ should overlay it with environment-specific values via
Kustomize overlays in `overlays/`.

## Apply

```bash
kubectl apply -k kubernetes/base
```

## Image build

Manifests reference `geospatial/backend:0.1.0` and `geospatial/frontend:0.1.0`.
Build and load images into your local cluster first:

```bash
docker build -t geospatial/backend:0.1.0 -f docker/backend.Dockerfile .
docker build -t geospatial/frontend:0.1.0 -f docker/frontend.Dockerfile .

# For kind:
kind load docker-image geospatial/backend:0.1.0
kind load docker-image geospatial/frontend:0.1.0
```
