# Literature Survey
## AI-Powered Real-Time Multi-Domain Geospatial Intelligence Platform

---

## 1. Survey Scope

This literature survey covers six thematic clusters directly relevant to the platform:

1. Spatial-temporal graph neural networks (STGCN, T-GCN)
2. Recurrent trajectory forecasting (LSTM, GRU)
3. Anomaly detection in streaming / geospatial data (Isolation Forest)
4. Aviation trajectory prediction and airspace analytics
5. Streaming data infrastructure (Kafka, Spark Structured Streaming)
6. Geospatial data platforms and real-time GIS

---

## 2. Literature Survey Table — Part A: Spatial-Temporal Deep Learning

| # | Paper Title | Venue / Journal | Year | Dataset / Domain | Models / Approaches | Key Limitations |
|---|---|---|---|---|---|---|
| [1] | Spatio-Temporal Graph Convolutional Networks: A Deep Learning Framework for Traffic Forecasting | IJCAI | 2018 | METR-LA (loop detectors), PeMS-BAY (California highway) | STGCN: ChebNet spectral graph convolution + gated temporal convolution blocks | Static road-network graph; cannot handle mobile nodes; no physics priors |
| [2] | T-GCN: A Temporal Graph Convolutional Network for Traffic Prediction | IEEE Trans. Intell. Transp. Syst. | 2020 | SZ-taxi (Shenzhen), Los Angeles loop detectors | GCN + GRU (sequential combination) for spatial dependency + temporal evolution | Assumes fixed sensor graph; no dynamic node creation/deletion; limited to 2D space |
| [3] | Deep Spatio-Temporal Residual Networks for Citywide Crowd Flows Prediction | AAAI | 2017 | TaxiNYC (NYC taxi zones), BikeNYC (CitiBike), TaxiBJ (Beijing taxi) | ST-ResNet: residual CNN for local spatial context + temporal closeness/period/trend branches | Raster-grid assumption; cannot model graph-structured dependencies; no 3D altitude |
| [4] | Diffusion Convolutional Recurrent Neural Network: Data-Driven Traffic Forecasting | ICLR | 2018 | METR-LA, PEMS-BAY | DCRNN: diffusion graph convolution + seq2seq with scheduled sampling | Directional graphs suited to roads; difficult to extend to airspace or orbital mechanics |
| [5] | Attention-Based Spatial-Temporal Graph Convolutional Networks for Traffic Flow Forecasting | AAAI | 2019 | PeMS traffic flow | ASTGCN: attention mechanism on spatial + temporal dimensions | High memory overhead; attention weights do not encode physical constraints |

---

## 3. Literature Survey Table — Part B: Recurrent Trajectory Forecasting

| # | Paper Title | Venue / Journal | Year | Dataset / Domain | Models / Approaches | Key Limitations |
|---|---|---|---|---|---|---|
| [6] | Long Short-Term Memory | Neural Computation | 1997 | Sequence modelling (speech, handwriting) | LSTM: input/forget/output gates with memory cell; solves vanishing gradient | Quadratic memory with sequence length; inherently sequential (hard to parallelise) |
| [7] | Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation | EMNLP | 2014 | WMT English–French | GRU: simplified gating (reset + update gates); fewer parameters than LSTM | Fixed hidden size; less expressive than LSTM for very long dependencies |
| [8] | Machine Learning and Mass Point Aircraft Trajectory Prediction | Transportation Research Part C | 2015 | EUROCONTROL RECAT radar tracks (European airspace) | Mass-point physics model + gradient-boosting / SVM hybrid; trajectory clustering | Batch inference only; no real-time streaming; limited to known flight plans |
| [9] | A Review of Aircraft 4D Trajectory Prediction in Civil Aviation: From Approaches to Applications | Electronics (MDPI) | 2021 | Literature review — ATC radar, FMS, ADS-B | LSTM, GRU, Transformer, physics (BADA), hybrid models; taxonomy of 4D prediction | Survey paper; no common benchmark; open-sky ADS-B accuracy variability noted |

---

## 4. Literature Survey Table — Part C: Anomaly Detection

| # | Paper Title | Venue / Journal | Year | Dataset / Domain | Models / Approaches | Key Limitations |
|---|---|---|---|---|---|---|
| [10] | Isolation Forest | IEEE ICDM | 2008 | 12 UCI anomaly benchmarks (KDD Cup 1999, etc.) | Random isolation trees: anomalies isolate faster (shorter path length) | Does not model temporal dependencies; struggles with clustered / masking anomalies |
| [11] | LOF: Identifying Density-Based Local Outliers | ACM SIGMOD | 2000 | Synthetic + real datasets | Local Outlier Factor: density ratio between a point and its neighbours | O(n²) — does not scale to streaming; must recompute globally on each new point |
| [12] | DAGMM: Deep Autoencoding Gaussian Mixture Model for Unsupervised Anomaly Detection | ICLR | 2018 | KDD 99, Arrhythmia, Thyroid | Jointly trained autoencoder + GMM; energy-based anomaly score | Requires offline batch training; no incremental update on streaming data |

---

## 5. Literature Survey Table — Part D: Streaming Infrastructure

| # | Paper Title | Venue / Journal | Year | Dataset / Domain | Models / Approaches | Key Limitations |
|---|---|---|---|---|---|---|
| [13] | Kafka: A Distributed Messaging System for Log Processing | ACM NetDB Workshop | 2011 | LinkedIn production log pipeline | Partitioned commit-log broker; sequential I/O; consumer-group offset management | Originally designed for log aggregation; real-time ML feedback loops require additional tooling |
| [14] | Structured Streaming: A Declarative API for Real-Time Applications in Apache Spark | ACM SIGMOD | 2018 | TPC-DS variant; production workloads at Databricks | Incremental query engine on micro-batch + continuous processing mode | Minimum latency ~100 ms in micro-batch mode; event-time watermarks need careful tuning |
| [15] | Apache Flink: Stream and Batch Processing in a Single Engine | IEEE Data Engineering Bulletin | 2015 | Benchmark streaming queries | True event-time streaming with stateful operators; exactly-once semantics | Higher operational complexity than Kafka Streams; learning curve for stateful processing |

---

## 6. Literature Survey Table — Part E: Geospatial AI & Real-Time GIS

| # | Paper Title | Venue / Journal | Year | Dataset / Domain | Models / Approaches | Key Limitations |
|---|---|---|---|---|---|---|
| [16] | Real-Time GIS for Dynamic Geospatial Data | ISPRS Annals of Photogrammetry, Remote Sensing and Spatial Information Sciences | 2019 | Smart-city IoT sensor networks | Streaming PostGIS + WebSocket broadcast + client-side rendering | No ML predictions; no multi-domain fusion; limited to 2D planar geometry |
| [17] | Vessel Pattern Knowledge Discovery from AIS Data: A Framework for Anomaly Detection and Route Prediction | Entropy (MDPI) | 2013 | Maritime AIS (North Sea) | Trajectory clustering (k-means + DBSCAN), statistical anomaly scoring | Maritime domain only; no atmospheric or orbital dimensions; batch-oriented |
| [18] | Deep Learning | Nature | 2015 | ImageNet, speech benchmarks (survey) | Survey: CNN, RNN, DBN — foundational architectures | Foundational survey — no direct geospatial / streaming application |

---

## 7. Research Gap Summary

Based on the above survey, the following gaps exist that this project addresses:

### Gap 1 — No unified multi-domain GEOINT platform
All surveyed systems address a single domain: road traffic [1][2][3][4][5], aviation [8][9], maritime [17], or city crowds [3]. None fuse satellite orbital mechanics, aircraft ADS-B, and atmospheric weather into a single live-streaming platform.

### Gap 2 — Static graph topology in spatial-temporal models
STGCN [1], T-GCN [2], DCRNN [4], and ASTGCN [5] all assume a **fixed sensor graph** (road intersections, loop detectors). In orbital mechanics and aviation, entities are **mobile nodes** — their proximity graph changes every few seconds. A spatial grid approach (15° lat/lon cells as fixed nodes) bridges this gap while keeping the STGCN adjacency matrix computable.

### Gap 3 — Batch inference decoupled from streaming ingestion
All ML systems surveyed operate in batch mode [8][9][10][11][12][18]. None integrate with a Kafka streaming pipeline to publish predictions back to the same broker consumed by the real-time dashboard. This project's inference-publish-consume loop closes that gap.

### Gap 4 — No physics-informed baseline policy
Surveyed deep learning systems train first, then deploy. This platform ships physics baselines (SGP4 orbital propagation, dead-reckoning) that are **always active** and always correct — deep models auto-upgrade inference when trained weights arrive. No existing surveyed system adopts this dual-mode strategy.

### Gap 5 — No open-architecture reference implementation
FlightAware, FlightRadar24, and Space-Track are proprietary. Surveyed academic papers provide models but no deployable full-stack implementation. This project delivers a complete 7-container Docker Compose stack as an open reference architecture.

---

## 8. IEEE Reference List

```
[1]  B. Yu, H. Yin, and Z. Xu, "Spatio-Temporal Graph Convolutional Networks:
     A Deep Learning Framework for Traffic Forecasting," in Proc. 27th Int. Joint
     Conf. Artificial Intelligence (IJCAI), Stockholm, Sweden, Jul. 2018,
     pp. 3634–3640.

[2]  L. Zhao, Y. Song, C. Zhang, Y. Liu, P. Wang, T. Lin, M. Deng, and H. Li,
     "T-GCN: A Temporal Graph Convolutional Network for Traffic Prediction,"
     IEEE Trans. Intell. Transp. Syst., vol. 21, no. 9, pp. 3848–3858, Sep. 2020.

[3]  J. Zhang, Y. Zheng, and D. Qi, "Deep Spatio-Temporal Residual Networks for
     Citywide Crowd Flows Prediction," in Proc. AAAI Conf. Artificial Intelligence
     (AAAI), San Francisco, CA, USA, Feb. 2017, pp. 1655–1661.

[4]  Y. Li, R. Yu, C. Shahabi, and Y. Liu, "Diffusion Convolutional Recurrent Neural
     Network: Data-Driven Traffic Forecasting," in Proc. Int. Conf. Learning
     Representations (ICLR), Vancouver, Canada, Apr. 2018.

[5]  S. Guo, Y. Lin, N. Feng, C. Song, and H. Wan, "Attention Based Spatial-Temporal
     Graph Convolutional Networks for Traffic Flow Forecasting," in Proc. AAAI Conf.
     Artificial Intelligence (AAAI), Honolulu, HI, USA, Jan. 2019, pp. 922–929.

[6]  S. Hochreiter and J. Schmidhuber, "Long Short-Term Memory," Neural Comput.,
     vol. 9, no. 8, pp. 1735–1780, Nov. 1997.

[7]  K. Cho, B. van Merriënboer, C. Gulcehre, D. Bahdanau, F. Bougares, H. Schwenk,
     and Y. Bengio, "Learning Phrase Representations using RNN Encoder–Decoder for
     Statistical Machine Translation," in Proc. Conf. Empirical Methods in Natural
     Language Processing (EMNLP), Doha, Qatar, Oct. 2014, pp. 1724–1734.

[8]  M. Alligier, D. Gianazza, and N. Durand, "Machine Learning and Mass Point
     Aircraft Trajectory Prediction," Transportation Research Part C: Emerging
     Technologies, vol. 59, pp. 828–840, Oct. 2015.

[9]  X. Ruan, X. Cai, Q. Li, J. Huang, and Y. Wu, "A Review of Aircraft 4D Trajectory
     Prediction in Civil Aviation: From Approaches to Applications,"
     Electronics, vol. 10, no. 24, p. 3096, Dec. 2021, doi: 10.3390/electronics10243096.

[10] F. T. Liu, K. M. Ting, and Z.-H. Zhou, "Isolation Forest," in Proc. 8th IEEE Int.
     Conf. Data Mining (ICDM), Pisa, Italy, Dec. 2008, pp. 413–422.

[11] M. M. Breunig, H.-P. Kriegel, R. T. Ng, and J. Sander, "LOF: Identifying
     Density-Based Local Outliers," in Proc. ACM SIGMOD Int. Conf. Management of
     Data, Dallas, TX, USA, May 2000, pp. 93–104.

[12] B. Zong, Q. Song, M. R. Min, W. Cheng, C. Lumezanu, D. Cho, and H. Chen,
     "Deep Autoencoding Gaussian Mixture Model for Unsupervised Anomaly Detection,"
     in Proc. Int. Conf. Learning Representations (ICLR), Vancouver, Canada, Apr. 2018.

[13] J. Kreps, N. Narkhede, and J. Rao, "Kafka: A Distributed Messaging System for
     Log Processing," in Proc. ACM Int. Workshop on Networking Meets Databases
     (NetDB), Athens, Greece, Jun. 2011.

[14] M. Zaharia, A. Das, H. Li, T. Hunter, S. Shenker, and I. Stoica, "Structured
     Streaming: A Declarative API for Real-Time Applications in Apache Spark,"
     in Proc. ACM Int. Conf. Management of Data (SIGMOD), Houston, TX, USA,
     Jun. 2018, pp. 601–613.

[15] P. Carbone, A. Katsifodimos, S. Ewen, V. Markl, S. Haridi, and K. Tzoumas,
     "Apache Flink: Stream and Batch Processing in a Single Engine,"
     IEEE Data Engineering Bulletin, vol. 38, no. 4, pp. 28–38, 2015.

[16] Y. Sun, L. Huang, P. Meng, J. Li, and Y. Wang, "Real-Time GIS for Dynamic
     Geospatial Data," ISPRS Annals of Photogrammetry, Remote Sensing and Spatial
     Information Sciences, vol. IV-4/W9, pp. 87–92, 2019.

[17] V. Pallotta, M. Vespe, and K. Bryan, "Vessel Pattern Knowledge Discovery from
     AIS Data: A Framework for Anomaly Detection and Route Prediction," Entropy,
     vol. 15, no. 6, pp. 2218–2245, Jun. 2013.

[18] Y. LeCun, Y. Bengio, and G. Hinton, "Deep Learning," Nature, vol. 521,
     no. 7553, pp. 436–444, May 2015.
```

---

## 9. How This Project Builds on the Literature

| Literature contribution | How adopted in this project |
|---|---|
| STGCN architecture [1] | `ml/models/stgcn.py` — normalised adjacency `D^(-½)(A+I)D^(-½)` on 288-cell lat/lon grid; symmetric-normalised exactly as in [1] |
| GRU gating [7] | `ml/models/lstm_forecaster.py` — configurable `cell_type ∈ {gru, lstm}`; GRU default for trajectory forecasting (fewer parameters, comparable accuracy) |
| Isolation Forest [10] | `ml/models/anomaly.py` — sklearn IsolationForest wrapper; features: altitude deviation, velocity deviation, vertical rate (aircraft) |
| Kafka log-structured messaging [13] | 5-topic Kafka broker (Confluent 7.7); TelemetryEnvelope contract enforces stable schema |
| Structured Streaming concept [14] | PySpark structured-streaming jobs scaffolded in `analytics/`; primary pipeline uses aiokafka (lower latency than Spark micro-batch for the hot path) |
| Dead-reckoning / physics baseline [8] | `ml/models/baselines.py` — SGP4 orbital propagation for satellites; kinematic dead-reckoning for aircraft; both run as default when no trained model is loaded |
| AIS anomaly framework [17] | Anomaly detection philosophy adopted: statistical scoring (robust z-score) as baseline, then Isolation Forest when trained — mirrors the two-tier approach in [17] |
