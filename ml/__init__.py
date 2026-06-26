"""Predictive spatio-temporal intelligence module.

Modular ML services for the geospatial monitoring platform:
- ``common``    — PostGIS access, spatial grids, model registry
- ``features``  — historical telemetry → ML-ready spatio-temporal datasets
- ``models``    — physics/statistical baselines + PyTorch LSTM/GRU/STGCN
- ``inference`` — near-real-time prediction service (baseline-or-trained)
- ``training``  — offline training + periodic retraining workflows

Inference runs on physics/statistical baselines by default and automatically
upgrades to trained model weights once they appear in the registry.
"""

__version__ = "0.4.0"
