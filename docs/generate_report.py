"""
Generate IEEE-style M.Tech project report as a Word document.
Source of truth: Project_Final_Presentation_improved.pptx + docs/ folder.
"""

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import os

OUT = r"D:\M.TECH\SEM-2\BD\Project\docs\IEEE_Project_Report.docx"

doc = Document()

# ── Page Setup ──────────────────────────────────────────────────────────────
for section in doc.sections:
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)

# ── Styles ──────────────────────────────────────────────────────────────────
style = doc.styles['Normal']
font = style.font
font.name = 'Times New Roman'
font.size = Pt(11)
style.paragraph_format.space_after = Pt(6)
style.paragraph_format.line_spacing = 1.15

for i in range(1, 4):
    hstyle = doc.styles[f'Heading {i}']
    hstyle.font.name = 'Times New Roman'
    hstyle.font.color.rgb = RGBColor(0, 0, 0)
    hstyle.font.bold = True
    if i == 1:
        hstyle.font.size = Pt(14)
        hstyle.paragraph_format.space_before = Pt(18)
        hstyle.paragraph_format.space_after = Pt(8)
    elif i == 2:
        hstyle.font.size = Pt(12)
        hstyle.paragraph_format.space_before = Pt(14)
        hstyle.paragraph_format.space_after = Pt(6)
    else:
        hstyle.font.size = Pt(11)
        hstyle.paragraph_format.space_before = Pt(10)
        hstyle.paragraph_format.space_after = Pt(4)


# ── Helper functions ────────────────────────────────────────────────────────

def add_centered(text, size=11, bold=False, space_after=6):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(size)
    run.bold = bold
    return p

def add_para(text, bold=False, italic=False, size=11, align=None, space_after=6):
    p = doc.add_paragraph()
    if align:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    return p

def add_figure_placeholder(caption_text, description=""):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(f"[FIGURE PLACEHOLDER — {description}]")
    run.font.name = 'Times New Roman'
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor(128, 128, 128)
    run.italic = True
    # Caption
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(10)
    r1 = cap.add_run(caption_text)
    r1.font.name = 'Times New Roman'
    r1.font.size = Pt(10)
    r1.italic = True

def add_table_caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.space_before = Pt(8)
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(10)
    run.italic = True

def make_table(headers, rows, col_widths=None):
    ncols = len(headers)
    table = doc.add_table(rows=1 + len(rows), cols=ncols)
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    # Header row
    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = ''
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(9)
        shading = OxmlElement('w:shd')
        shading.set(qn('w:fill'), 'D9E2F3')
        shading.set(qn('w:val'), 'clear')
        cell._tc.get_or_add_tcPr().append(shading)
    # Data rows
    for i, row_data in enumerate(rows):
        for j, val in enumerate(row_data):
            cell = table.rows[i + 1].cells[j]
            cell.text = ''
            p = cell.paragraphs[0]
            run = p.add_run(str(val))
            run.font.name = 'Times New Roman'
            run.font.size = Pt(9)
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return table

def add_bullet(text, bold_prefix=""):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(2)
    if bold_prefix:
        r1 = p.add_run(bold_prefix)
        r1.bold = True
        r1.font.name = 'Times New Roman'
        r1.font.size = Pt(11)
        r2 = p.add_run(text)
        r2.font.name = 'Times New Roman'
        r2.font.size = Pt(11)
    else:
        run = p.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(11)


# ═══════════════════════════════════════════════════════════════════════════
# TITLE PAGE
# ═══════════════════════════════════════════════════════════════════════════
for _ in range(4):
    doc.add_paragraph()

add_centered("AMRITA VISHWA VIDYAPEETHAM", 16, bold=True, space_after=4)
add_centered("School of Computing, Bengaluru", 13, space_after=20)

add_centered("M.Tech Big Data Analytics", 13, bold=True, space_after=4)
add_centered("Semester 2 — Project Report", 13, space_after=30)

add_centered("Real-Time Multi-Domain Geospatial Intelligence", 20, bold=True, space_after=2)
add_centered("and Predictive Analytics Platform", 20, bold=True, space_after=30)

add_centered("Submitted by:", 12, space_after=4)
add_centered("Anil Kumar", 14, bold=True, space_after=2)
add_centered("Reg No: BL.SC.P2DSC25006", 12, space_after=20)

add_centered("Under the Guidance of:", 12, space_after=4)
add_centered("[Guide Name]", 14, bold=True, space_after=2)
add_centered("School of Computing, Bengaluru", 12, space_after=30)

add_centered("May 2026", 13, bold=True)

doc.add_page_break()


# ═══════════════════════════════════════════════════════════════════════════
# ABSTRACT
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('Abstract', level=1)

add_para(
    "This project presents a scalable, real-time multi-domain geospatial intelligence platform "
    "that unifies satellite tracking, aircraft surveillance, and weather monitoring into a single "
    "streaming architecture. The system ingests live data from public APIs (CelesTrak, OpenSky "
    "Network, Open-Meteo) through Apache Kafka, persists to PostGIS, and delivers predictive "
    "analytics via a modular ML service featuring GRU/LSTM trajectory forecasting, Spatio-Temporal "
    "Graph Convolutional Networks (STGCN) for density prediction, and Isolation Forest anomaly "
    "detection [1][4][5][7]."
)

add_para(
    "The platform operates on a baseline-or-trained policy where physics-based and statistical "
    "baselines (SGP4 orbital propagation, dead-reckoning, robust z-score) are always active, with "
    "trained PyTorch models auto-upgrading inference without service restarts. A cinematic 4-mode "
    "dashboard (Space 3D, Air 2D, Weather, Analytics) visualizes 126 satellites, 1,500+ aircraft, "
    "and 6 weather stations with predictive overlays at 20–24 fps. Apache Spark Structured "
    "Streaming adds scalable analytics including KMeans clustering, XGBoost risk scoring, and "
    "windowed aggregations [9][10]."
)

add_para(
    "Keywords: Real-time geospatial intelligence, Apache Kafka, PostGIS, STGCN, GRU/LSTM, "
    "Isolation Forest, predictive analytics, CesiumJS, MapLibre GL, PySpark Structured Streaming, "
    "microservice architecture, WebSocket.",
    italic=True, size=10
)


# ═══════════════════════════════════════════════════════════════════════════
# 1. INTRODUCTION
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('1. Introduction', level=1)

add_para(
    "Geospatial monitoring systems have become indispensable for aviation safety, space situational "
    "awareness, and weather-driven risk management. However, existing platforms operate in isolation: "
    "satellite tracking systems (e.g., Space-Track, CelesTrak) provide batch orbital data without "
    "real-time streaming; aircraft surveillance platforms (e.g., FlightRadar24, FlightAware) offer "
    "live ADS-B tracking but lack predictive intelligence; and weather services (e.g., Open-Meteo, "
    "Weather.gov) deliver forecasts without cross-domain correlation capabilities."
)

add_para(
    "This project addresses these limitations by designing and implementing a unified real-time "
    "geospatial intelligence platform that integrates all three domains—satellite, aircraft, and "
    "weather—into a single streaming architecture with predictive AI capabilities. The platform "
    "ingests live telemetry from public APIs, streams it through Apache Kafka, persists it in "
    "PostGIS with spatial indexing, runs machine learning inference every 20 seconds, and delivers "
    "results to a cinematic 4-mode visualization dashboard via WebSocket."
)

add_para(
    "The system follows a seven-step end-to-end data flow: (1) fetch live data from CelesTrak, "
    "OpenSky, and Open-Meteo APIs; (2) standardize all incoming data into a common TelemetryEnvelope "
    "format; (3) stream standardized events through Apache Kafka for decoupling, scalability, and "
    "replay capability; (4) process events in the backend with snapshot caching, PostGIS persistence, "
    "and WebSocket fan-out; (5) store location-aware telemetry in PostGIS for spatial queries and "
    "historical analysis; (6) run ML prediction cycles every 20 seconds covering forecasting, anomaly "
    "detection, density prediction, and conjunction screening; and (7) render results on a real-time "
    "frontend dashboard using CesiumJS for 3D satellite visualization, MapLibre GL for 2D aircraft "
    "tracking, and Recharts for analytics."
)

add_figure_placeholder(
    "Fig. 1. End-to-end data flow of the geospatial intelligence platform.",
    "End-to-End Data Flow Story — 7 Steps from APIs to Dashboard"
)


# ═══════════════════════════════════════════════════════════════════════════
# 2. PROBLEM STATEMENT
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('2. Problem Statement', level=1)

add_para(
    "Current geospatial monitoring systems suffer from four critical limitations:"
)

add_bullet("Satellite, aircraft, and weather systems operate independently with no unified view, "
           "preventing cross-domain correlation and holistic situational awareness.",
           bold_prefix="Domain Silos: ")

add_bullet("Traditional systems rely on periodic batch updates (minutes to hours), inadequate for "
           "time-critical applications like conjunction screening or airspace anomaly detection.",
           bold_prefix="Batch Processing Latency: ")

add_bullet("Existing platforms are purely observational—they show current state but cannot "
           "forecast trajectories, predict congestion, or detect anomalies in real-time.",
           bold_prefix="No Predictive Intelligence: ")

add_bullet("Monolithic architectures cannot handle the throughput of 45,000+ daily flights and "
           "8,000+ active satellites while maintaining sub-second data freshness.",
           bold_prefix="Scalability Constraints: ")

add_para(
    "Research Question: Can a unified distributed streaming platform deliver real-time multi-domain "
    "tracking AND predictive AI at production scale?",
    bold=True, space_after=10
)


# ═══════════════════════════════════════════════════════════════════════════
# 3. MOTIVATION
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('3. Motivation', level=1)

add_para(
    "Three converging trends make unified geospatial intelligence both feasible and timely:"
)

add_bullet("CelesTrak (free TLE data), OpenSky Network (ADS-B), Open-Meteo (weather forecasts), "
           "and RainViewer (radar imagery) provide real-time data without API keys or licensing costs.",
           bold_prefix="Public API Availability: ")

add_bullet("Apache Kafka [9] enables decoupled, replay-capable, backpressure-aware event streaming; "
           "PostGIS provides native geospatial persistence with GiST spatial indexes for efficient "
           "spatial queries.",
           bold_prefix="Mature Streaming Infrastructure: ")

add_bullet("STGCN [1], LSTM/GRU [4][5], and Isolation Forest [7] models are proven for "
           "spatial-temporal forecasting and anomaly detection, but have never been applied to a "
           "unified multi-domain streaming platform.",
           bold_prefix="Spatial-Temporal Deep Learning Maturity: ")

add_para(
    "The scale of the problem is substantial: over 45,000 daily commercial flights, 8,000+ active "
    "satellites in orbit, and $520 billion in annual weather-related losses (NOAA, 2023) demand "
    "real-time, cross-domain monitoring with predictive capabilities."
)


# ═══════════════════════════════════════════════════════════════════════════
# 4. LITERATURE SURVEY
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('4. Literature Survey', level=1)

doc.add_heading('4.1 Spatio-Temporal Deep Learning', level=2)
add_para(
    "Yu et al. [1] introduced the Spatio-Temporal Graph Convolutional Network (STGCN), combining "
    "ChebNet graph convolutions with gated temporal convolutions for traffic flow prediction. While "
    "effective on static road networks, STGCN assumes fixed graph topology, limiting its applicability "
    "to mobile entities like satellites and aircraft. Zhao et al. [2] proposed T-GCN, integrating "
    "Graph Convolutional Networks with GRU units for temporal modeling, but remained constrained to "
    "fixed sensor graphs in two dimensions. Li et al. [3] developed DCRNN using diffusion "
    "convolutions with sequence-to-sequence architectures, but their approach requires directional "
    "road graph structures that do not generalize to free-moving aerospace entities."
)

doc.add_heading('4.2 Trajectory Forecasting', level=2)
add_para(
    "Long Short-Term Memory (LSTM) networks [4] introduced gating mechanisms for capturing long-term "
    "temporal dependencies, forming the foundation for sequence prediction tasks. Cho et al. [5] "
    "simplified this architecture with Gated Recurrent Units (GRU), reducing parameters while "
    "maintaining comparable performance. Alligier et al. [6] proposed physics-based mass-point "
    "aircraft models for trajectory prediction, achieving accurate results but limited to batch "
    "processing without streaming capabilities."
)

doc.add_heading('4.3 Anomaly Detection', level=2)
add_para(
    "Liu et al. [7] introduced Isolation Forest, using random partition trees to efficiently isolate "
    "anomalous observations without requiring distance or density calculations. Breunig et al. [8] "
    "proposed LOF (Local Outlier Factor) for density-based outlier identification, but its O(n²) "
    "complexity precludes real-time streaming applications. Zong et al. proposed DAGMM combining "
    "deep autoencoders with Gaussian Mixture Models, but requiring offline batch training only."
)

doc.add_heading('4.4 Streaming Infrastructure', level=2)
add_para(
    "Kreps et al. [9] introduced Apache Kafka as a distributed commit log capable of high-throughput "
    "event streaming with replay capabilities. Zaharia et al. [10] developed Spark Structured "
    "Streaming for micro-batch stream processing, enabling SQL-like operations over continuous data "
    "flows with exactly-once semantics."
)

doc.add_heading('4.5 Geospatial Visualization', level=2)
add_para(
    "Sun et al. [11] explored real-time GIS for dynamic spatial visualization, demonstrating the "
    "feasibility of browser-based geospatial rendering. LeCun et al. [12] provided foundational "
    "deep learning theory underpinning the spatial-temporal models employed in this work."
)

add_table_caption("Table I: Summary of Literature Survey")
make_table(
    ["Category", "Key Work", "Year", "Contribution", "Limitation"],
    [
        ["Spatial-Temporal DL", "STGCN (Yu et al.) [1]", "2018", "ChebNet graph conv + gated temporal conv", "Static road graph, no mobile nodes"],
        ["Spatial-Temporal DL", "T-GCN (Zhao et al.) [2]", "2020", "GCN + GRU for traffic prediction", "Fixed sensor graph, 2D only"],
        ["Spatial-Temporal DL", "DCRNN (Li et al.) [3]", "2018", "Diffusion conv + seq2seq", "Directional road graphs only"],
        ["Trajectory Forecast", "LSTM (Hochreiter) [4]", "1997", "Long-term memory gating", "Quadratic memory, sequential"],
        ["Trajectory Forecast", "GRU (Cho et al.) [5]", "2014", "Simplified gating, fewer params", "Fixed hidden size"],
        ["Anomaly Detection", "Isolation Forest [7]", "2008", "Random partition trees", "No temporal dependencies"],
        ["Anomaly Detection", "LOF (Breunig) [8]", "2000", "Local density outlier", "O(n²), no streaming"],
        ["Streaming Infra", "Kafka [9]", "2011", "Distributed commit log", "Originally for logs"],
        ["Streaming Infra", "Structured Streaming [10]", "2018", "Micro-batch processing", "100ms+ latency floor"],
        ["Geospatial AI", "Real-Time GIS [11]", "2019", "Dynamic spatial visualization", "No ML, no multi-domain"],
    ],
    col_widths=[1.2, 1.4, 0.5, 1.8, 1.6]
)


# ═══════════════════════════════════════════════════════════════════════════
# 5. RESEARCH GAPS
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('5. Research Gaps', level=1)

add_para(
    "A systematic analysis of the literature reveals seven key gaps that this work addresses:"
)

add_table_caption("Table II: Research Gaps Addressed by This Work")
make_table(
    ["Dimension", "State of the Art", "This Work"],
    [
        ["Domain Coverage", "Single domain (traffic OR maritime OR satellite)", "Tri-domain: satellite + aircraft + weather"],
        ["Data Freshness", "Batch processing (minutes to hours)", "Sub-second via Kafka + WebSocket"],
        ["Prediction Type", "Separate offline models per domain", "Unified 20s inference cycle across domains"],
        ["Graph Model", "Fixed sensor/road graphs", "Dynamic 288-cell spatial grid (15° resolution)"],
        ["Anomaly Detection", "Offline batch scoring", "Real-time every 20s (IF + robust z-score)"],
        ["Architecture", "Monolithic or proprietary", "7-container microservice, open architecture"],
        ["Baseline Policy", "Train-or-nothing", "Physics baselines always active, auto-upgrade"],
    ],
    col_widths=[1.3, 2.5, 2.7]
)


# ═══════════════════════════════════════════════════════════════════════════
# 6. PROPOSED SYSTEM
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('6. Proposed System', level=1)

add_para(
    "We propose a unified real-time geospatial intelligence platform with the following key design principles:"
)

add_bullet("Satellite (CelesTrak TLE + SGP4), Aircraft (OpenSky ADS-B + OAuth2), and "
           "Weather (Open-Meteo + RainViewer) ingested through a common TelemetryEnvelope contract.",
           bold_prefix="Tri-Domain Unification: ")

add_bullet("Apache Kafka (5 topics) decouples ingestion, persistence, ML inference, and "
           "visualization with replay capability and backpressure handling [9].",
           bold_prefix="Streaming-First Architecture: ")

add_bullet("GRU/LSTM trajectory forecasting, STGCN density prediction on a 288-cell spatial grid, "
           "Isolation Forest anomaly detection, and pairwise conjunction screening—all "
           "publishing every 20 seconds.",
           bold_prefix="Predictive Intelligence: ")

add_bullet("Physics baselines (SGP4, dead-reckoning) always active; trained PyTorch models "
           "auto-upgrade inference via shared file registry with zero service restarts.",
           bold_prefix="Baseline-or-Trained Policy: ")

add_bullet("4-mode visualization (Space 3D via CesiumJS, Air 2D via MapLibre, Weather, Analytics) "
           "with predictive overlays at 20–24 fps for 1,500+ simultaneous entities.",
           bold_prefix="Cinematic Dashboard: ")

add_bullet("PySpark Structured Streaming for KMeans congestion hotspots, XGBoost risk scoring, "
           "robust-z anomaly scoring, and windowed aggregations [10].",
           bold_prefix="Spark Analytics Layer: ")


# ═══════════════════════════════════════════════════════════════════════════
# 7. SYSTEM ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('7. System Architecture', level=1)

add_para(
    "The platform follows a layered microservice architecture deployed as seven Docker containers "
    "communicating over a shared bridge network (geo_net). The architecture comprises four logical layers: "
    "data sources, ingestion, processing (backend + ML + Spark), and visualization."
)

add_figure_placeholder(
    "Fig. 2. System architecture showing data sources, ingestion layer, Kafka, backend, ML service, "
    "Spark analytics, and frontend dashboard.",
    "System Architecture Diagram"
)

doc.add_heading('7.1 Data Sources', level=2)
add_para(
    "The platform ingests live data from four external sources: CelesTrak (TLE orbital elements + "
    "SGP4 propagation for satellite positions), OpenSky Network (ADS-B transponder data with OAuth2 "
    "client-credentials authentication), Open-Meteo (weather forecast API for 6 global cities), and "
    "RainViewer (animated radar reflectivity tiles). All sources are publicly accessible and keyless "
    "except OpenSky, which uses optional OAuth2 for higher rate limits."
)

doc.add_heading('7.2 Ingestion Layer', level=2)
add_para(
    "Three independent asynchronous adapters run as a single container (geo-ingestion), each "
    "converting domain-specific API responses into the unified TelemetryEnvelope schema before "
    "publishing to Kafka. The satellite adapter fetches TLE files from CelesTrak every 6 hours, "
    "runs SGP4 propagation to compute current positions, and publishes ~100 satellite positions "
    "every 10 seconds. The aircraft adapter authenticates via OAuth2, fetches 500–1,500 live "
    "aircraft every 60 seconds, and implements exponential backoff (45s→600s) on HTTP 429 "
    "rate-limit responses. The weather adapter polls Open-Meteo every 5 minutes for 6 global city "
    "stations."
)

doc.add_heading('7.3 Apache Kafka Streaming Layer', level=2)
add_para(
    "Apache Kafka [9] serves as the central nervous system with five topics: geo.satellite.telemetry, "
    "geo.aircraft.telemetry, geo.weather.observations, geo.predictions.satellite, and "
    "geo.predictions.aircraft. Kafka provides three critical properties: (1) decoupling—producers "
    "and consumers operate independently; (2) scalability—services can be scaled without "
    "reconfiguration; and (3) replay capability—on restart, consumers replay from earliest "
    "offset. Producers use idempotent mode (enable_idempotence=True) with acks='all' for "
    "exactly-once delivery semantics."
)

add_figure_placeholder(
    "Fig. 3. Kafka topic topology showing producers, consumers, and data flow rates.",
    "Kafka Pipeline Diagram — 5 Topics, Producers, Consumers"
)

doc.add_heading('7.4 Backend Processing Layer', level=2)
add_para(
    "The FastAPI backend (geo-backend) serves as the central processing hub with REST API, "
    "WebSocket channels, and Kafka consumer bridge. On startup, it primes an in-memory snapshot "
    "store from PostGIS (last 2 hours of telemetry) so the dashboard shows data immediately. "
    "When a Kafka message arrives, the message router checks its type: telemetry messages update "
    "the snapshot store, queue for PostGIS persistence (batched at 200 events or every 2 seconds), "
    "and broadcast to domain-specific WebSocket channels; prediction messages update the prediction "
    "cache and broadcast to the predictions WebSocket channel."
)

doc.add_heading('7.5 PostGIS Storage Layer', level=2)
add_para(
    "PostgreSQL 16 with PostGIS 3.4 provides the persistent storage layer with native geospatial "
    "capabilities. PostGIS is chosen for three reasons: (1) native spatial queries using functions "
    "like ST_DWithin for proximity searches; (2) GiST spatial indexes for fast lookups on geographic "
    "columns; and (3) historical telemetry storage enabling time-series analysis and ML training data "
    "accumulation. All position columns use Geography(POINT, 4326) with SRID=4326."
)

add_table_caption("Table III: PostGIS Database Schema (12 Tables)")
make_table(
    ["Table", "Key Columns", "Index", "Write Pattern"],
    [
        ["satellites", "norad_id (UNIQUE), name, operator", "GiST on norad_id", "UPSERT on conflict"],
        ["satellite_telemetry", "satellite_id FK, recorded_at, alt_km", "B-tree on recorded_at", "Append-only"],
        ["aircraft", "icao24 (UNIQUE), callsign, country", "GiST on icao24", "UPSERT on conflict"],
        ["aircraft_telemetry", "aircraft_id FK, recorded_at, alt_m", "B-tree on recorded_at", "Append-only"],
        ["weather_stations", "station_code (UNIQUE), name, location", "GiST on station_code", "UPSERT on conflict"],
        ["weather_observations", "station_id FK, recorded_at, temp_c", "B-tree on recorded_at", "Append-only"],
        ["prediction_log", "domain, generated_at, kind, payload", "B-tree(domain, time DESC)", "ML service insert"],
        ["density_snapshot", "domain, resolution, grid JSONB", "B-tree(domain, bucket DESC)", "Feature pipeline"],
        ["analytics.stream_aggregates", "domain, window_start/end, count", "B-tree on domain", "Spark micro-batch"],
        ["analytics.congestion_hotspots", "domain, cluster_id, lat/lon, radius", "B-tree on domain", "Spark KMeans"],
        ["analytics.anomaly_scores", "domain, entity_key, z_score", "B-tree on domain", "Spark robust-z"],
        ["analytics.risk_predictions", "domain, cell_row/col, risk_score", "B-tree on domain", "Spark XGBoost/GBT"],
    ],
    col_widths=[1.8, 1.8, 1.5, 1.4]
)

doc.add_heading('7.6 ML Prediction Service', level=2)
add_para(
    "The ML inference service (geo-ml) executes a 20-second prediction cycle. On each cycle, it reads "
    "the latest telemetry state from Kafka consumers, runs SatellitePredictor (4 tasks: trajectory via "
    "SGP4, conjunction risk via pairwise ECEF distance, density grid on a 288-cell 15° map, "
    "anomaly detection via z-score/Isolation Forest) and AircraftPredictor (3 tasks: dead-reckoning "
    "trajectory, density grid, anomaly detection), then publishes results to Kafka prediction topics. "
    "CPU-bound inference runs in a thread-pool executor to avoid blocking the Kafka consumer."
)

doc.add_heading('7.7 Spark Analytics Layer', level=2)
add_para(
    "PySpark Structured Streaming (geo-spark) provides scalable analytics through four parallel "
    "streaming jobs, each triggered every 30 seconds: (1) Stream Aggregates—windowed counts, "
    "average altitude, and average speed per domain in 60-second windows; (2) Congestion Hotspots—"
    "KMeans clustering (k=6 for aircraft, k=5 for satellites) identifying dense geographic zones; "
    "(3) Anomaly Scoring—robust z-score using median and MAD for outlier-resistant detection; "
    "and (4) Risk Prediction—XGBoost/GBT models predicting 15-minute risk scores per grid cell [10]."
)

doc.add_heading('7.8 Frontend Visualization', level=2)
add_para(
    "The React 18 dashboard (geo-frontend) provides four visualization modes: Space Mode (CesiumJS "
    "3D globe with satellite orbits, density grids, anomaly halos, and AI risk panel), Air Mode "
    "(MapLibre GL 2D map with 1,500+ aircraft icons, congestion heatmaps, and forecast trajectories), "
    "Weather Mode (RainViewer radar tiles, temperature heatmap, 280-particle animated wind field), and "
    "Analytics Mode (14-panel AI Operations Intelligence Center with model status, severity-ranked "
    "alerts, horizon toggle, and timeline replay). All modes share a common WebSocket live-data pipeline "
    "with 100ms throttling to prevent UI freezing."
)

add_figure_placeholder(
    "Fig. 4. Dashboard visualization — Space Mode (3D CesiumJS globe with satellite orbits).",
    "INSERT SPACE MODE SCREENSHOT HERE"
)
add_figure_placeholder(
    "Fig. 5. Dashboard visualization — Air Mode (2D MapLibre GL with 1,500+ aircraft).",
    "INSERT AIR MODE SCREENSHOT HERE"
)
add_figure_placeholder(
    "Fig. 6. Dashboard visualization — Weather Mode (radar, temperature heatmap, wind field).",
    "INSERT WEATHER MODE SCREENSHOT HERE"
)
add_figure_placeholder(
    "Fig. 7. Dashboard visualization — Analytics Mode (14-panel AI Operations Center).",
    "INSERT ANALYTICS MODE SCREENSHOT HERE"
)


# ═══════════════════════════════════════════════════════════════════════════
# 8. METHODOLOGY
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('8. Methodology', level=1)

add_para(
    "The project was implemented in five iterative phases, each building on the previous and validated "
    "against a live running stack with real data streams:"
)

add_bullet("FastAPI backend, Kafka + Zookeeper, PostgreSQL/PostGIS, Docker Compose with "
           "health checks, TelemetryEnvelope contract definition.",
           bold_prefix="Phase 1 — Core Infrastructure: ")

add_bullet("Three async adapters (CelesTrak SGP4, OpenSky ADS-B with OAuth2, Open-Meteo) "
           "producing to Kafka. Backend persistence consumer, in-memory snapshot store, WebSocket fan-out.",
           bold_prefix="Phase 2 — Live Ingestion: ")

add_bullet("Mode-switched UI: Space (CesiumJS 3D), Air (MapLibre GL 2D with imperative "
           "requestAnimationFrame rendering at 20–24 fps), Weather (RainViewer radar + "
           "temperature heatmap + 280-particle wind field), and Analytics dashboard.",
           bold_prefix="Phase 3 — Cinematic Dashboard: ")

add_bullet("ML module with GRU/LSTM, STGCN, Isolation Forest + 7 physics/statistical "
           "baselines. 20-second inference cycle, prediction Kafka topics, predictive dashboard "
           "overlays, OpenSky OAuth2 integration with cached Bearer tokens.",
           bold_prefix="Phase 4 — Predictive AI: ")

add_bullet("PySpark Structured Streaming: windowed aggregates, KMeans congestion hotspots, "
           "MAD-based anomaly scoring, XGBoost/GBT risk prediction. Additive analytics.* schema in PostGIS.",
           bold_prefix="Phase 5 — Spark Analytics: ")


# ═══════════════════════════════════════════════════════════════════════════
# 9. DATA INGESTION PIPELINE
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('9. Data Ingestion Pipeline', level=1)

doc.add_heading('9.1 Satellite Adapter (CelesTrak + SGP4)', level=2)
add_para(
    "The satellite adapter fetches Two-Line Element (TLE) files from CelesTrak every 6 hours and "
    "caches them in memory. For each inference tick (every 10 seconds), the adapter runs SGP4 "
    "orbital propagation to compute each satellite’s current Earth-Centered Inertial (ECI) "
    "position and velocity, then converts to geodetic coordinates (longitude, latitude, altitude) "
    "via GMST rotation. The adapter publishes approximately 100 satellite positions per tick to "
    "the geo.satellite.telemetry Kafka topic, yielding ~600 events per minute."
)

doc.add_heading('9.2 Aircraft Adapter (OpenSky + OAuth2)', level=2)
add_para(
    "The aircraft adapter authenticates using OAuth2 client-credentials flow to obtain Bearer tokens "
    "(cached with 30-second early expiry). It fetches 500–1,500 live aircraft state vectors "
    "every 60 seconds. On HTTP 429 rate-limit responses, the adapter implements exponential backoff "
    "(45s → 90s → 180s → 360s → 600s cap), with the consecutive_429 counter "
    "resetting on any successful request. A fallback chain (OAuth2 → Basic auth → Anonymous) "
    "ensures continued operation even if credentials expire."
)

doc.add_heading('9.3 Weather Adapter (Open-Meteo)', level=2)
add_para(
    "The weather adapter polls the Open-Meteo forecast API every 5 minutes for 6 globally distributed "
    "city stations (London, New York, Tokyo, Sydney, Mumbai, São Paulo). Each response includes "
    "temperature, relative humidity, apparent temperature, precipitation, rain, weather code, cloud "
    "cover, pressure, wind speed, and wind direction. No API key is required."
)

doc.add_heading('9.4 TelemetryEnvelope Contract', level=2)
add_para(
    "All three adapters convert their domain-specific API responses into a common TelemetryEnvelope "
    "schema (Pydantic-validated) containing: domain (satellite|aircraft|weather), source identifier, "
    "event_id (UUID4), recorded_at (ISO 8601 timestamp), position (longitude, latitude, altitude_m), "
    "and a domain-specific payload object. This unified schema enables the backend to process all "
    "domains identically and simplifies Kafka topic routing."
)

add_figure_placeholder(
    "Fig. 8. Data ingestion pipeline showing three adapters, TelemetryEnvelope conversion, and Kafka publishing.",
    "INSERT INGESTION PIPELINE DIAGRAM HERE"
)

add_table_caption("Table IV: Dataset Description")
make_table(
    ["Data Source", "Domain", "Update Rate", "Volume", "Key Fields"],
    [
        ["CelesTrak (TLE + SGP4)", "Satellite", "~10s × 100 sats", "~600 events/min", "NORAD ID, lat, lon, alt_km, velocity"],
        ["OpenSky (ADS-B)", "Aircraft", "~60s polling", "500–1,500/batch", "ICAO24, callsign, lat, lon, alt_m, vel"],
        ["Open-Meteo (Forecast)", "Weather", "~300s × 6 cities", "~1.2 events/min", "Station, temp, humidity, wind, pressure"],
        ["RainViewer (Radar)", "Overlay", "~10 min frames", "8 animated frames", "Radar reflectivity tile URLs"],
    ],
    col_widths=[1.5, 0.8, 1.2, 1.2, 1.8]
)


# ═══════════════════════════════════════════════════════════════════════════
# 10. KAFKA STREAMING WORKFLOW
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('10. Kafka Streaming Workflow', level=1)

add_para(
    "Apache Kafka acts as the central nervous system of the platform. Every piece of data flows "
    "through one of five topics. Kafka provides three critical properties for this architecture: "
    "(1) Decoupling — producers and consumers operate independently, allowing the ingestion "
    "layer to publish at its own rate without waiting for backend processing; (2) Scalability — "
    "new consumers (e.g., the Spark analytics layer) can be added without modifying existing services; "
    "and (3) Replay capability — consumers with auto_offset_reset='earliest' catch up on any "
    "missed messages after a restart."
)

add_table_caption("Table V: Kafka Topic Configuration")
make_table(
    ["Topic", "Producer", "Consumer(s)", "Throughput"],
    [
        ["geo.satellite.telemetry", "Satellite Adapter", "Backend + ML Service", "~600 events/min"],
        ["geo.aircraft.telemetry", "Aircraft Adapter", "Backend + ML Service", "~1,500 events/60s"],
        ["geo.weather.observations", "Weather Adapter", "Backend only", "~6 events/5 min"],
        ["geo.predictions.satellite", "ML Service", "Backend only", "~1 doc/20s"],
        ["geo.predictions.aircraft", "ML Service", "Backend only", "~1 doc/20s"],
    ],
    col_widths=[2.0, 1.3, 1.7, 1.5]
)

add_para(
    "Producers use enable_idempotence=True with acks='all' and linger_ms=50 for exactly-once delivery "
    "and batching efficiency. The consumer offset is set to 'earliest' so that if any service "
    "restarts, it catches up on missed messages. When OpenSky returns HTTP 429, the aircraft adapter "
    "backs off exponentially while Kafka retains all pending data for other consumers."
)


# ═══════════════════════════════════════════════════════════════════════════
# 11. BACKEND ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('11. Backend Architecture', level=1)

add_para(
    "The FastAPI backend (geo-backend) is the central processing hub providing REST APIs, WebSocket "
    "channels, and Kafka consumer bridge functionality. It uses Python 3.11 with async I/O, "
    "SQLAlchemy 2.0 async for database operations, and GeoAlchemy2 for spatial column support."
)

doc.add_heading('11.1 Startup Sequence', level=2)
add_para(
    "On startup, the backend executes five steps: (1) create database tables via SQLAlchemy; "
    "(2) load the last 2 hours of telemetry from PostGIS into the in-memory snapshot store "
    "(ensuring the dashboard shows data immediately even if ingestion has not started); "
    "(3) start the PersistenceWriter background queue; (4) connect to Kafka as a consumer; "
    "and (5) start the message router that dispatches incoming Kafka messages to the appropriate "
    "handlers."
)

doc.add_heading('11.2 Message Processing', level=2)
add_para(
    "When a Kafka message arrives, the message router checks its type. Telemetry messages follow "
    "three parallel paths: update the in-memory snapshot store, queue for PostGIS persistence "
    "(batched at 200 events or every 2 seconds for write efficiency), and broadcast to the "
    "domain-specific WebSocket channel. Prediction messages update the prediction cache and "
    "broadcast to the predictions WebSocket channel."
)

doc.add_heading('11.3 REST API', level=2)
add_para(
    "The backend exposes 14 REST endpoints under /api/v1, including health monitoring (/health, "
    "/healthz, /readyz), domain-specific latest data (/satellites/latest, /aircraft/latest, "
    "/weather/latest) served from the in-memory snapshot store, prediction endpoints "
    "(/predictions/satellite, /predictions/aircraft), ML status (/ml/status), and Spark analytics "
    "endpoints (/analytics/summary, /analytics/hotspots, /analytics/risk). Swagger UI documentation "
    "is available at /docs."
)

doc.add_heading('11.4 WebSocket Channels', level=2)
add_para(
    "Four WebSocket channels provide real-time data delivery: satellite (~10 updates/second for 126 "
    "satellites), aircraft (~1,500 events every 60 seconds in burst delivery), weather (~6 events "
    "every 5 minutes), and predictions (~1 document every 20 seconds from ML service). The frontend "
    "handles WebSocket data through a 5-step pipeline: frame arrival → entity map storage → "
    "100ms batched update → single React state update → imperative map rendering at "
    "20–24 fps."
)

add_figure_placeholder(
    "Fig. 9. Backend architecture showing startup sequence and Kafka message routing.",
    "INSERT BACKEND INTERNAL ARCHITECTURE DIAGRAM HERE"
)


# ═══════════════════════════════════════════════════════════════════════════
# 12. POSTGIS STORAGE LAYER
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('12. PostGIS Storage Layer', level=1)

add_para(
    "PostgreSQL 16 with PostGIS 3.4 serves as the persistent storage layer. PostGIS is chosen for "
    "three critical reasons: (1) native spatial queries using ST_DWithin, ST_Distance, and other "
    "spatial functions; (2) GiST spatial indexes enabling efficient geographic lookups on position "
    "columns; and (3) historical telemetry storage enabling time-series analysis and ML training "
    "data accumulation. The database uses three PostGIS extensions: postgis, postgis_topology, and "
    "uuid-ossp."
)

add_para(
    "The schema contains 12 tables organized into three categories: entity tables (satellites, "
    "aircraft, weather_stations) using UPSERT semantics on unique identifiers; telemetry tables "
    "(satellite_telemetry, aircraft_telemetry, weather_observations) with append-only write patterns "
    "and B-tree indexes on recorded_at for temporal queries; ML tables (prediction_log, "
    "density_snapshot) storing inference results and feature snapshots; and analytics tables "
    "(analytics.stream_aggregates, analytics.congestion_hotspots, analytics.anomaly_scores, "
    "analytics.risk_predictions) written by Spark streaming jobs."
)


# ═══════════════════════════════════════════════════════════════════════════
# 13. ML PREDICTION PIPELINE
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('13. ML Prediction Pipeline', level=1)

doc.add_heading('13.1 Inference Cycle', level=2)
add_para(
    "The ML inference service executes a continuous 20-second prediction cycle. On startup, it waits "
    "10 seconds for telemetry to accumulate, then enters the main loop: read all live state from "
    "Kafka consumer state maps, run SatellitePredictor (4 tasks), run AircraftPredictor (3 tasks), "
    "publish results to Kafka prediction topics, and sleep 20 seconds before repeating. CPU-bound "
    "inference runs in a thread-pool executor (loop.run_in_executor) to avoid blocking the Kafka "
    "consumer coroutine."
)

doc.add_heading('13.2 SatellitePredictor', level=2)
add_para(
    "The SatellitePredictor executes four sequential tasks per cycle: (1) Trajectory Forecasting "
    "using SGP4 orbital propagation over a 90-minute horizon with 5-minute steps, producing "
    "predicted positions (longitude, latitude, altitude, velocity) for each satellite; "
    "(2) Conjunction Risk screening using pairwise ECEF distance computation with a 50km threshold, "
    "where risk = 0.65 × proximity_factor + 0.35 × imminence_factor; "
    "(3) Density Grid prediction on a 288-cell (12×24) spatial grid at 15° resolution; "
    "and (4) Anomaly Detection using robust z-score (≥ 3.5 threshold) or Isolation Forest "
    "with 128 estimator trees."
)

doc.add_heading('13.3 AircraftPredictor', level=2)
add_para(
    "The AircraftPredictor executes three sequential tasks per cycle: (1) Trajectory Forecasting "
    "using great-circle dead-reckoning over a 30-minute horizon with 5-minute steps, skipping "
    "aircraft that are on ground, stationary (velocity ≤ 1 m/s), or have stale data (> 180s); "
    "(2) Density Grid prediction on the same 288-cell spatial grid; and (3) Anomaly Detection "
    "using robust z-score on features [altitude_m, velocity_ms, vertical_rate_ms], with a minimum "
    "of 8 airborne aircraft required before scoring activates."
)

doc.add_heading('13.4 Model Registry and Hot-Swap', level=2)
add_para(
    "A file-backed model registry at /app/ml/registry stores 6 model keys (satellite_forecaster, "
    "satellite_density_stgcn, satellite_anomaly, aircraft_forecaster, aircraft_density_stgcn, "
    "aircraft_anomaly). Each key has a .pt/.pkl weights file and .json metadata file. The hot-swap "
    "lifecycle enables zero-downtime model upgrades: the trainer writes weights to the shared Docker "
    "volume (RW for geo-ml, RO for geo-backend), the next inference cycle (≤20s) detects file "
    "modification time changes, lazily imports PyTorch, loads the state dict, and the prediction "
    "document’s model block automatically flips from the baseline label to the trained label. "
    "Torch is never imported unless trained weights exist, keeping the container image lean (~250MB)."
)

add_figure_placeholder(
    "Fig. 10. ML inference pipeline showing 20-second cycle, predictor tasks, and model registry hot-swap.",
    "INSERT ML INFERENCE PIPELINE DIAGRAM HERE"
)


# ═══════════════════════════════════════════════════════════════════════════
# 14. SPARK STRUCTURED STREAMING ANALYTICS
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('14. Spark Structured Streaming Analytics', level=1)

add_para(
    "PySpark 3.5 Structured Streaming (geo-spark) provides scalable analytics through four parallel "
    "streaming jobs, each consuming from Kafka telemetry topics and writing to the analytics.* "
    "schema in PostGIS. All jobs share a 30-second trigger interval and fault-tolerant processing "
    "(exceptions are logged but never crash the streaming query)."
)

add_table_caption("Table VI: Spark Analytics Streaming Jobs")
make_table(
    ["Job", "Input", "Processing", "Output Table"],
    [
        ["Stream Aggregates", "All 3 Kafka telemetry topics", "60-second windowed counts, avg altitude, avg speed", "analytics.stream_aggregates"],
        ["Congestion Hotspots", "Aircraft + satellite positions", "KMeans clustering (k=6 aircraft, k=5 satellite)", "analytics.congestion_hotspots"],
        ["Anomaly Scoring", "Aircraft telemetry micro-batches", "Robust z-score (median + MAD method)", "analytics.anomaly_scores"],
        ["Risk Prediction", "Telemetry binned into 15° grid", "XGBoost/GBT 15-minute risk prediction", "analytics.risk_predictions"],
    ],
    col_widths=[1.3, 1.7, 2.0, 1.5]
)


# ═══════════════════════════════════════════════════════════════════════════
# 15. FRONTEND VISUALIZATION SYSTEM
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('15. Frontend Visualization System', level=1)

add_para(
    "The frontend (geo-frontend) is built with React 18, Vite 5, and provides a cinematic 4-mode "
    "intelligence dashboard. Only one heavy visualization context (CesiumJS or MapLibre) is mounted "
    "at a time to prevent WebGL context leaks."
)

doc.add_heading('15.1 Space Mode (CesiumJS 3D)', level=2)
add_para(
    "Renders satellite orbits on a 3D CesiumJS globe using Cesium Entity API. Features include "
    "288-cell density grid visualization via RectangleGraphics, forecast trajectory lines via "
    "PolylineGraphics, anomaly halos around detected outliers, and an AI Risk panel showing "
    "conjunction risk assessments."
)

doc.add_heading('15.2 Air Mode (MapLibre GL 2D)', level=2)
add_para(
    "Renders 1,500+ aircraft on a 2D MapLibre GL dark basemap using pre-colored raster icons per "
    "altitude band. Imperative source.setData() calls via truthRef in a requestAnimationFrame loop "
    "achieve 20–24 fps rendering. Features include congestion heatmap overlays and forecast "
    "trajectory lines."
)

doc.add_heading('15.3 Weather Mode (MapLibre GL 2D)', level=2)
add_para(
    "Displays RainViewer radar reflectivity tiles (8 animated frames), a temperature heatmap layer, "
    "a 280-particle animated wind field, and an infrared cloud overlay with opacity controls."
)

doc.add_heading('15.4 Analytics Mode (Recharts)', level=2)
add_para(
    "A 14-panel AI Operations Intelligence Center built with Recharts, featuring model status "
    "indicators, severity-ranked alert feeds, horizon toggle (30/60/90 minutes), conjunction risk "
    "bars, anomaly sparklines, cross-domain weather-airspace correlation, and timeline replay."
)

doc.add_heading('15.5 Performance Optimization', level=2)
add_para(
    "Key performance rules enforced throughout the frontend: 100ms WebSocket coalescing (never one "
    "re-render per frame), imperative requestAnimationFrame rendering (React never re-renders the "
    "map directly), stable empty FeatureCollection props to prevent source clobbering, dead-reckoning "
    "for stale tracks under 180 seconds before pinning, and strict single-viewport rule ensuring "
    "only one WebGL context is mounted at a time. Entity caps are enforced (satellite: 4,000, "
    "aircraft: 8,000) with oldest entries dropped when exceeded."
)


# ═══════════════════════════════════════════════════════════════════════════
# 16. ALGORITHMS AND MODELS
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('16. Algorithms and Models', level=1)

add_para(
    "The platform implements seven prediction tasks, each with a physics-based or statistical "
    "baseline that is always active, and an optional trained deep learning model that auto-upgrades "
    "inference when weights become available."
)

add_table_caption("Table VII: Algorithms and ML Models")
make_table(
    ["Task", "Baseline (Always Active)", "Trained Model", "Key Details"],
    [
        ["Satellite Trajectory", "SGP4 orbital propagation", "GRU/LSTM Forecaster", "90-min horizon, 5-min steps, 4 features"],
        ["Aircraft Trajectory", "Great-circle dead-reckoning", "GRU/LSTM Forecaster", "30-min horizon, 5-min steps, 5 features"],
        ["Satellite Density", "Propagate-and-rebin", "STGCN (288 nodes)", "15° grid, 12×24 cells, spectral conv"],
        ["Aircraft Density", "Dead-reckon-and-rebin", "STGCN (288 nodes)", "D^(-½)(A+I)D^(-½) adjacency"],
        ["Satellite Anomaly", "Robust z-score (≥ 3.5)", "Isolation Forest (128 trees)", "Features: alt_km, velocity_kms"],
        ["Aircraft Anomaly", "Robust z-score (≥ 3.5)", "Isolation Forest (128 trees)", "Features: alt_m, vel_ms, vert_rate"],
        ["Conjunction Screen", "Pairwise ECEF distance", "— (analytic only)", "50km threshold, weighted risk score"],
    ],
    col_widths=[1.3, 1.5, 1.5, 2.2]
)

add_para(
    "The STGCN model uses a 288-node spatial graph based on a 15° latitude/longitude grid "
    "(12 rows × 24 columns). The adjacency matrix is constructed using symmetric normalized "
    "Laplacian: D^(-½)(A+I)D^(-½), where A is the adjacency matrix of 4-connected grid "
    "neighbors and I is the identity matrix. The model maintains a rolling deque (maxlen=12) of "
    "historical density snapshots as temporal input. Trained models are stored in the file-backed "
    "registry and loaded lazily on the next inference cycle."
)


# ═══════════════════════════════════════════════════════════════════════════
# 17. EXPERIMENTAL SETUP
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('17. Experimental Setup', level=1)

add_para(
    "All experiments were conducted on a Docker Compose deployment with 7 containers (geo-zookeeper, "
    "geo-kafka, geo-postgres, geo-ingestion, geo-backend, geo-ml, geo-frontend) plus geo-spark for "
    "analytics. The runtime environment comprised Python 3.11 (backend, ingestion, ML), PostgreSQL "
    "16 + PostGIS 3.4, Apache Kafka 7.7.0, PySpark 3.5.2, React 18 + Vite 5, and Nginx 1.27."
)

add_para(
    "Data volumes during testing: 126 live satellites tracked, 1,512 aircraft per snapshot, 6 weather "
    "stations, yielding ~600 satellite events/min, ~1,500 aircraft events/60s batch, and ~1.2 weather "
    "events/min. ML configuration: inference interval 20 seconds, satellite horizon 90 minutes with "
    "5-minute steps, aircraft horizon 30 minutes with 5-minute steps, density grid at 15° "
    "resolution (288 cells, 12×24), conjunction threshold 50km."
)

add_para(
    "Validation was performed against the live running stack with real data streams using a 12-item "
    "checklist covering container health, API responses, ML predictions, dashboard rendering, and "
    "performance metrics. All tests used real-time data from public APIs, not synthetic or cached data."
)

add_table_caption("Table VIII: Technology Stack")
make_table(
    ["Layer", "Technology", "Purpose"],
    [
        ["Backend", "Python 3.11, FastAPI, SQLAlchemy 2.0 Async", "REST + WebSocket API, async I/O"],
        ["Streaming", "Apache Kafka + Zookeeper", "Event streaming, 5 topics, replay-capable"],
        ["Database", "PostgreSQL 16 + PostGIS 3.4", "Geospatial persistence, GiST spatial indexes"],
        ["ML Inference", "NumPy, SGP4, scikit-learn", "Baselines + Isolation Forest (torch-free)"],
        ["ML Training", "PyTorch (GRU/LSTM, STGCN)", "Offline model training, registry write"],
        ["Analytics", "PySpark 3.5, Spark MLlib, XGBoost", "Structured Streaming, KMeans, GBT"],
        ["Frontend", "React 18, Vite 5, CesiumJS, MapLibre GL", "3D/2D visualization, 20–24 fps rendering"],
        ["Charts", "Recharts", "Analytics dashboard charts and sparklines"],
        ["Infrastructure", "Docker Compose (7 containers)", "Container orchestration, health checks"],
        ["Kubernetes", "Kustomize manifests", "Production deployment scaffolding"],
    ],
    col_widths=[1.2, 2.8, 2.5]
)


# ═══════════════════════════════════════════════════════════════════════════
# 18. RESULTS AND ANALYSIS
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('18. Results and Analysis', level=1)

add_para(
    "The system was validated during a continuous live operation spanning approximately 4–5 hours "
    "with all 7 Docker containers healthy. Results demonstrate successful real-time processing across "
    "all three domains."
)

add_table_caption("Table IX: Results and Analysis")
make_table(
    ["Metric", "Satellite Domain", "Aircraft Domain"],
    [
        ["Entities Tracked", "126 satellites", "1,512 aircraft (1,198 airborne)"],
        ["Forecasts per Cycle", "100 (90-min horizon)", "459 (30-min horizon, 739 stale filtered)"],
        ["Anomalies per Cycle", "5 (e.g., INTERCOSMOS, SL-14 R/B)", "121 (unusual altitude/velocity/rate)"],
        ["Conjunctions", "0 (50km threshold)", "—"],
        ["Active Forecaster", "SGP4 physics baseline", "Dead-reckoning baseline"],
        ["Active Density Model", "Propagation-based", "Propagation-based"],
        ["Active Anomaly Model", "Robust z-score", "Robust z-score"],
        ["Inference Latency", "< 1s per cycle", "< 1s per cycle"],
        ["Publish Interval", "~20s", "~20s"],
    ],
    col_widths=[2.0, 2.2, 2.3]
)

add_para(
    "The SatellitePredictor successfully forecast trajectories for 100 satellites per cycle using "
    "SGP4 orbital propagation, with 5 anomalies detected per cycle (e.g., INTERCOSMOS and SL-14 R/B "
    "debris showing unusual orbital parameters). The AircraftPredictor processed 459 airborne aircraft "
    "per cycle (filtering 739 stale entries from the 1,198 airborne out of 1,512 total), detecting 121 "
    "anomalies per cycle based on unusual altitude, velocity, or vertical rate patterns. Zero "
    "conjunction events were detected during testing (50km threshold), consistent with the relatively "
    "sparse orbital regime of the tracked 126 satellites."
)


# ═══════════════════════════════════════════════════════════════════════════
# 19. PERFORMANCE METRICS
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('19. Performance Metrics', level=1)

add_table_caption("Table X: Detailed Performance Metrics")
make_table(
    ["Component", "Metric", "Value"],
    [
        ["Kafka", "Topics Active", "5 (near-zero consumer lag)"],
        ["Kafka", "Satellite Throughput", "~600 events/min (10s × 100)"],
        ["Kafka", "Aircraft Throughput", "~1,500 events/60s batch"],
        ["Backend", "Health Status", "All 6 components healthy"],
        ["Backend", "Snapshot Priming", "Last 2h from PostGIS on startup"],
        ["ML Service", "Cycle Time", "< 1s for inference + publish"],
        ["ML Service", "Registry State", "0/6 trained (baselines active by design)"],
        ["Frontend", "Render FPS", "20–24 fps (imperative rAF)"],
        ["Frontend", "WS Throttle", "100ms coalescing"],
        ["Frontend", "Mode Switch", "< 500ms, no WebGL context leak"],
        ["Docker", "All Containers", "7/7 healthy (~4–5h uptime)"],
        ["OAuth2", "Rate Limit Events", "0 (cached Bearer tokens effective)"],
    ],
    col_widths=[1.3, 1.8, 3.4]
)

add_para(
    "Key performance highlights: (1) Kafka maintained near-zero consumer lag across all 5 topics, "
    "confirming the streaming backbone operates within capacity; (2) the ML service completes its "
    "entire inference cycle (satellite + aircraft prediction) in under 1 second, well within the "
    "20-second budget; (3) frontend rendering sustains 20–24 fps through imperative "
    "requestAnimationFrame updates with 100ms WebSocket coalescing; and (4) OAuth2 Bearer token "
    "caching eliminated all rate-limit (HTTP 429) events during the validation period."
)

add_figure_placeholder(
    "Fig. 11. Live validation evidence — /api/v1/health JSON response showing all 6 components healthy.",
    "INSERT /api/v1/health RESPONSE SCREENSHOT HERE"
)
add_figure_placeholder(
    "Fig. 12. Docker container health — docker compose ps showing 7/7 containers healthy.",
    "INSERT docker compose ps OUTPUT SCREENSHOT HERE"
)


# ═══════════════════════════════════════════════════════════════════════════
# 20. ADVANTAGES
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('20. Advantages', level=1)

add_bullet("First open-architecture platform unifying satellite, aircraft, and weather domains into "
           "a single streaming pipeline with real-time predictive AI.")
add_bullet("Baseline-or-trained policy ensures operational value from day one—physics baselines "
           "(SGP4, dead-reckoning) work without any ML training, while trained models auto-upgrade seamlessly.")
add_bullet("Sub-second data freshness via Kafka + WebSocket, versus minutes/hours in batch systems. "
           "Near-zero consumer lag across all 5 topics.")
add_bullet("Handles 1,500+ simultaneous entities at 20–24 fps through imperative "
           "requestAnimationFrame rendering without React re-render overhead.")
add_bullet("Modular microservice architecture (7 Docker containers) enables independent scaling, "
           "fault isolation, and technology upgrades per service.")
add_bullet("Zero-downtime model upgrade: trainer writes to shared registry volume, inference picks "
           "up within 20s, frontend reflects within 15s—no service restarts required.")
add_bullet("Cross-domain correlation capabilities: weather impact on airspace, conjunction risk "
           "with traffic density, anomaly detection across all domains.")


# ═══════════════════════════════════════════════════════════════════════════
# 21. LIMITATIONS
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('21. Limitations', level=1)

add_bullet("All ML models currently operate on baselines only—trained PyTorch models "
           "(GRU/LSTM, STGCN) require sufficient data accumulation (30+ days for STGCN) and "
           "scheduled offline training.")
add_bullet("Single Kafka broker with 1 partition per topic—production deployment needs "
           "multi-broker KRaft cluster with replication for fault tolerance.")
add_bullet("Weather domain lacks predictive intelligence—weather_forecaster LSTM and "
           "weather_anomaly detection are roadmap items requiring NWP data beyond free APIs.")
add_bullet("No production observability stack—Prometheus, Grafana, OpenTelemetry, and Sentry "
           "are planned but not yet implemented.")
add_bullet("Anomaly detection is statistical, not operational—flagged entities are filtering "
           "hints, not ground truth. Severity thresholds need re-tuning for deployment scale.")
add_bullet("Frontend supports a single user viewport—no multi-user dashboards or "
           "collaborative workflows yet.")


# ═══════════════════════════════════════════════════════════════════════════
# 22. FUTURE WORK
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('22. Future Work', level=1)

doc.add_heading('22.1 Near-Term (3–6 months)', level=2)
add_bullet("Nightly retraining schedule (aircraft_anomaly Isolation Forest first).")
add_bullet("Weather predictive intelligence (LSTM forecaster + weather anomaly detection).")
add_bullet("Production observability: Prometheus + Grafana + Sentry + OpenTelemetry.")

doc.add_heading('22.2 Medium-Term (6–18 months)', level=2)
add_bullet("Dynamic GNN replacing static spatial grid for graph-based predictions.")
add_bullet("Aircraft route inference (callsign + heading + altitude → destination).")
add_bullet("Full historical replay over arbitrary time windows with time slider UI.")

doc.add_heading('22.3 Long-Term (18+ months)', level=2)
add_bullet("Reinforcement learning for predictive airspace management.")
add_bullet("Edge intelligence deployment (TFLite/ONNX for edge nodes).")
add_bullet("Real STGCN training after 30+ days of density_snapshot accumulation.")
add_bullet("Federated learning across distributed geospatial monitoring nodes.")


# ═══════════════════════════════════════════════════════════════════════════
# 23. CONCLUSION
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('23. Conclusion', level=1)

add_para(
    "This project successfully demonstrates a unified real-time geospatial intelligence platform "
    "that integrates satellite tracking, aircraft surveillance, and weather monitoring through a "
    "scalable streaming architecture with predictive AI capabilities. The key contributions are:"
)

add_bullet("Successfully integrated satellite tracking (CelesTrak), aircraft surveillance (OpenSky), "
           "and weather monitoring (Open-Meteo) through a common TelemetryEnvelope contract and Apache "
           "Kafka streaming pipeline.",
           bold_prefix="Unified Three Domains: ")

add_bullet("Demonstrated real-time processing of 126 satellites, 1,512 aircraft, and 6 weather "
           "stations with near-zero Kafka consumer lag and sub-second data freshness via 5 topics "
           "and WebSocket fan-out.",
           bold_prefix="Streams at Scale: ")

add_bullet("Implemented a complete ML inference service publishing 100 satellite and 459 aircraft "
           "forecasts every 20 seconds, with trajectory forecasting, density prediction, anomaly "
           "detection, and conjunction screening.",
           bold_prefix="Delivers Predictive AI: ")

add_bullet("Baseline-or-trained policy ensures physics baselines (SGP4, dead-reckoning, robust "
           "z-score) work from day one, with transparent model labeling and zero-downtime "
           "auto-upgrade path.",
           bold_prefix="Operates Honestly: ")

add_bullet("4-mode cinematic dashboard renders 1,500+ entities at 20–24 fps with predictive "
           "overlays, a 14-panel AI Ops Intelligence Center, and cross-domain correlation.",
           bold_prefix="Visualizes Intelligently: ")


# ═══════════════════════════════════════════════════════════════════════════
# 24. REFERENCES
# ═══════════════════════════════════════════════════════════════════════════
doc.add_heading('References', level=1)

refs = [
    '[1]  B. Yu, H. Yin, and Z. Zhu, "Spatio-Temporal Graph Convolutional Networks: A Deep Learning Framework for Traffic Flow Forecasting," in Proc. IJCAI, 2018.',
    '[2]  L. Zhao et al., "T-GCN: A Temporal Graph Convolutional Network for Traffic Prediction," IEEE Trans. Intell. Transp. Syst., vol. 21, no. 9, pp. 3848–3858, 2020.',
    '[3]  Y. Li et al., "Diffusion Convolutional Recurrent Neural Network: Data-Driven Traffic Forecasting," in Proc. ICLR, 2018.',
    '[4]  S. Hochreiter and J. Schmidhuber, "Long Short-Term Memory," Neural Computation, vol. 9, no. 8, pp. 1735–1780, 1997.',
    '[5]  K. Cho et al., "Learning Phrase Representations using RNN Encoder-Decoder for Statistical Machine Translation," in Proc. EMNLP, 2014.',
    '[6]  R. Alligier et al., "Machine Learning Applied to Airborne Trajectory Prediction," in Proc. ATM R&D Seminar, 2015.',
    '[7]  F. T. Liu, K. M. Ting, and Z.-H. Zhou, "Isolation Forest," in Proc. IEEE ICDM, 2008, pp. 413–422.',
    '[8]  M. Breunig et al., "LOF: Identifying Density-Based Local Outliers," in Proc. ACM SIGMOD, 2000, pp. 93–104.',
    '[9]  J. Kreps, N. Narkhede, and J. Rao, "Kafka: A Distributed Messaging System for Log Processing," in Proc. NetDB Workshop, 2011.',
    '[10] M. Zaharia et al., "Structured Streaming: A Declarative API for Real-Time Applications in Apache Spark," in Proc. ACM SIGMOD, 2018.',
    '[11] Z. Sun et al., "Real-Time GIS for Dynamic Mapping and Geovisualization," in Proc. ISPRS, 2019.',
    '[12] Y. LeCun, Y. Bengio, and G. Hinton, "Deep Learning," Nature, vol. 521, pp. 436–444, 2015.',
]

for ref in refs:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.first_line_indent = Inches(-0.3)
    run = p.add_run(ref)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(10)


# ── Headers and Footers ─────────────────────────────────────────────────────
for section in doc.sections:
    header = section.header
    hp = header.paragraphs[0] if header.paragraphs else header.add_paragraph()
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hr = hp.add_run("M.Tech Big Data Analytics — Semester 2 Project Report")
    hr.font.name = 'Times New Roman'
    hr.font.size = Pt(9)
    hr.font.color.rgb = RGBColor(128, 128, 128)

    footer = section.footer
    fp = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run("Anil Kumar (BL.SC.P2DSC25006) — School of Computing, Bengaluru")
    fr.font.name = 'Times New Roman'
    fr.font.size = Pt(9)
    fr.font.color.rgb = RGBColor(128, 128, 128)


# ── Save ─────────────────────────────────────────────────────────────────────
doc.save(OUT)
print(f"Report saved to: {OUT}")

# Count content
para_count = len(doc.paragraphs)
table_count = len(doc.tables)
print(f"Paragraphs: {para_count}")
print(f"Tables: {table_count}")
print("Sections: Title, Abstract, 1-Introduction, 2-Problem, 3-Motivation, 4-LitSurvey,")
print("  5-ResearchGaps, 6-ProposedSystem, 7-SysArch, 8-Methodology, 9-Ingestion,")
print("  10-Kafka, 11-Backend, 12-PostGIS, 13-ML, 14-Spark, 15-Frontend, 16-Algorithms,")
print("  17-ExpSetup, 18-Results, 19-Performance, 20-Advantages, 21-Limitations,")
print("  22-FutureWork, 23-Conclusion, References")
print("Figure placeholders: 12")
print("Tables: 10")
