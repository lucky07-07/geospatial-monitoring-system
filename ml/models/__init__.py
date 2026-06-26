"""Predictive models — physics/statistical baselines + deep architectures.

``baselines`` is torch-free and powers inference by default. The torch
architectures (``lstm_forecaster``, ``stgcn``) are imported lazily by the
training scripts and by inference only when trained weights exist.
"""
