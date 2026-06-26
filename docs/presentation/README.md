# Academic Presentation Package

**Title:** AI-Powered Real-Time Multi-Domain Geospatial Intelligence and Predictive Analytics Platform

**Degree:** M.Tech — Big Data Analytics (Semester 2 Project)

Generated: 2026-05-15

---

## Contents

| File | Description |
|---|---|
| [01_presentation_outline.md](01_presentation_outline.md) | Complete slide-by-slide content (Introduction → Conclusion, ~20 slides) |
| [02_literature_survey.md](02_literature_survey.md) | Real-paper survey table, research gaps, IEEE reference list |
| [03_viva_preparation.md](03_viva_preparation.md) | Examiner Q&A bank — technical, design, and defence questions |
| [04_report_structure.md](04_report_structure.md) | Full thesis report chapter outline with suggested section lengths |

---

## Quick reference — key numbers for defence

| Metric | Value |
|---|---|
| Live satellites tracked | 126 |
| Live aircraft tracked | 1,512 |
| Weather observation stations | 6 |
| Satellite prediction forecasts / cycle | 100 (90-min horizon, 5-min step) |
| Aircraft prediction forecasts / cycle | 459 (30-min horizon, 5-min step) |
| Aircraft anomalies flagged / cycle | 121 |
| Satellite anomalies flagged / cycle | 5 |
| ML prediction publish interval | ~20 s |
| Frontend WebSocket throttle | 100 ms |
| Frontend rAF render rate | 20–24 fps |
| Kafka topics | 5 (3 telemetry + 2 prediction) |
| Containerised services | 7 |
| Supported dashboard modes | 4 (Space / Air / Weather / Analytics) |
| PyTorch model architectures | 3 (GRU/LSTM, STGCN, Isolation Forest) |
| Density grid resolution | 15° lat/lon → 288 cells (12 × 24) |
