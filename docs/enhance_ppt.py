"""
Enhance existing Project_Final_Presentation.pptx
- Add deeper implementation details to existing slides
- Insert new technical slides AFTER relevant existing ones
- Add API flow, internal processing, DB schema details
- Add placeholders for screenshots
- DO NOT change existing slide content or design
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
import copy, os

# ── Design Constants (matching existing PPT) ──
SLIDE_WIDTH = Emu(12192000)
SLIDE_HEIGHT = Emu(6858000)
CRIMSON = RGBColor(0xB8, 0x11, 0x4F)
DARK_CRIMSON = RGBColor(0xA4, 0x12, 0x3F)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLACK = RGBColor(0x00, 0x00, 0x00)
DARK_GRAY = RGBColor(0x33, 0x33, 0x33)
MED_GRAY = RGBColor(0x66, 0x66, 0x66)
LIGHT_GRAY = RGBColor(0xE7, 0xE6, 0xE6)
ACCENT_BLUE = RGBColor(0x44, 0x72, 0xC4)
TEAL = RGBColor(0x0D, 0x94, 0x88)
NAVY = RGBColor(0x0A, 0x11, 0x28)

FONT_TITLE = "Georgia"
FONT_BODY = "Times New Roman"
FONT_CODE = "Consolas"
FOOTER_TEXT = "School of Computing, Bengaluru"

LEFT_MARGIN = Inches(0.5)
CONTENT_TOP = Inches(1.2)
CONTENT_WIDTH = Inches(12.0)

SRC = r"D:\M.TECH\SEM-2\BD\Project\docs\Project_Final_Presentation.pptx"
DST = r"D:\M.TECH\SEM-2\BD\Project\docs\Project_Final_Presentation.pptx"

prs = Presentation(SRC)

# ── Helpers (same style as original) ──

def add_footer(slide, slide_num):
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(6.95), SLIDE_WIDTH, Inches(0.55))
    line.fill.solid(); line.fill.fore_color.rgb = CRIMSON; line.line.fill.background()
    txBox = slide.shapes.add_textbox(Inches(3.5), Inches(7.0), Inches(6), Inches(0.4))
    tf = txBox.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    run = p.add_run(); run.text = FOOTER_TEXT
    run.font.name = FONT_BODY; run.font.size = Pt(11); run.font.color.rgb = WHITE
    txBox2 = slide.shapes.add_textbox(Inches(0.15), Inches(7.0), Inches(0.8), Inches(0.4))
    tf2 = txBox2.text_frame; p2 = tf2.paragraphs[0]
    run2 = p2.add_run(); run2.text = str(slide_num)
    run2.font.name = FONT_BODY; run2.font.size = Pt(10); run2.font.color.rgb = WHITE


def add_title_bar(slide, title_text):
    txBox = slide.shapes.add_textbox(LEFT_MARGIN, Inches(0.46), CONTENT_WIDTH, Inches(0.56))
    tf = txBox.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; run = p.add_run()
    run.text = title_text; run.font.name = FONT_TITLE
    run.font.size = Pt(30); run.font.bold = True; run.font.color.rgb = DARK_CRIMSON


def add_section_header(slide, text, top):
    txBox = slide.shapes.add_textbox(LEFT_MARGIN, top, CONTENT_WIDTH, Inches(0.35))
    tf = txBox.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; run = p.add_run()
    run.text = text; run.font.name = FONT_TITLE
    run.font.size = Pt(17); run.font.bold = True; run.font.color.rgb = DARK_CRIMSON


def add_body(slide, text, top=None, height=None, font_size=15, bold=False,
             color=None, align=PP_ALIGN.LEFT, width=None, left=None):
    l = left if left else LEFT_MARGIN
    t = top if top else CONTENT_TOP
    w = width if width else CONTENT_WIDTH
    h = height if height else Inches(5.0)
    txBox = slide.shapes.add_textbox(l, t, w, h)
    tf = txBox.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = align
    run = p.add_run(); run.text = text
    run.font.name = FONT_BODY; run.font.size = Pt(font_size)
    run.font.bold = bold; run.font.color.rgb = color if color else DARK_GRAY
    return txBox


def add_bullets(slide, items, left=None, top=None, width=None, height=None,
                font_size=14, color=None, spacing=Pt(4)):
    l = left if left else Inches(0.7)
    t = top if top else CONTENT_TOP
    w = width if width else Inches(11.5)
    h = height if height else Inches(5.0)
    txBox = slide.shapes.add_textbox(l, t, w, h)
    tf = txBox.text_frame; tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = spacing; p.level = 0
        pPr = p._p.get_or_add_pPr()
        for ch in list(pPr):
            if 'buNone' in ch.tag or 'buChar' in ch.tag: pPr.remove(ch)
        pPr.append(pPr.makeelement(qn('a:buChar'), {'char': '•'}))
        if isinstance(item, tuple):
            r1 = p.add_run(); r1.text = item[0]
            r1.font.name = FONT_BODY; r1.font.size = Pt(font_size)
            r1.font.bold = True; r1.font.color.rgb = color if color else DARK_GRAY
            r2 = p.add_run(); r2.text = item[1]
            r2.font.name = FONT_BODY; r2.font.size = Pt(font_size)
            r2.font.color.rgb = color if color else DARK_GRAY
        else:
            run = p.add_run(); run.text = item
            run.font.name = FONT_BODY; run.font.size = Pt(font_size)
            run.font.color.rgb = color if color else DARK_GRAY
    return txBox


def add_code_block(slide, text, left, top, width, height):
    """Add monospaced code-like text block with light background."""
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid(); shape.fill.fore_color.rgb = RGBColor(0xF5, 0xF0, 0xF0)
    shape.line.color.rgb = RGBColor(0xCC, 0xCC, 0xCC); shape.line.width = Pt(1)
    tf = shape.text_frame; tf.word_wrap = True; tf.margin_left = Pt(8); tf.margin_top = Pt(4)
    p = tf.paragraphs[0]
    run = p.add_run(); run.text = text
    run.font.name = FONT_CODE; run.font.size = Pt(11); run.font.color.rgb = DARK_GRAY
    return shape


def add_table(slide, headers, rows, left=None, top=None, width=None,
              col_widths=None, font_size=12):
    l = left if left else Inches(0.5)
    t = top if top else Inches(1.8)
    w = width if width else Inches(12.0)
    n_rows = len(rows) + 1; n_cols = len(headers)
    table_h = Inches(0.35 * n_rows)
    ts = slide.shapes.add_table(n_rows, n_cols, l, t, w, table_h)
    table = ts.table
    if col_widths:
        for i, cw in enumerate(col_widths): table.columns[i].width = cw
    for j, h in enumerate(headers):
        cell = table.cell(0, j); cell.text = h
        cell.fill.solid(); cell.fill.fore_color.rgb = CRIMSON
        for para in cell.text_frame.paragraphs:
            para.font.name = FONT_BODY; para.font.size = Pt(font_size)
            para.font.bold = True; para.font.color.rgb = WHITE
            para.alignment = PP_ALIGN.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = table.cell(i + 1, j); cell.text = str(val)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(0xF5, 0xF0, 0xF0) if i % 2 == 0 else WHITE
            for para in cell.text_frame.paragraphs:
                para.font.name = FONT_BODY; para.font.size = Pt(font_size)
                para.font.color.rgb = DARK_GRAY
    return ts


def add_placeholder_box(slide, label, left, top, width, height):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid(); shape.fill.fore_color.rgb = RGBColor(0xF8, 0xF4, 0xF5)
    shape.line.color.rgb = CRIMSON; shape.line.width = Pt(2)
    tf = shape.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    run = p.add_run(); run.text = f"[ {label} ]"
    run.font.name = FONT_TITLE; run.font.size = Pt(14)
    run.font.color.rgb = MED_GRAY; run.font.italic = True
    p.space_before = Pt(20)


def add_shape_box(slide, label, left, top, width, height, fill_color=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid(); shape.fill.fore_color.rgb = fill_color if fill_color else CRIMSON
    shape.line.fill.background()
    tf = shape.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    run = p.add_run(); run.text = label
    run.font.name = FONT_BODY; run.font.size = Pt(10)
    run.font.bold = True; run.font.color.rgb = WHITE


def add_right_arrow(slide, left, top, width, height):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, left, top, width, height)
    shape.fill.solid(); shape.fill.fore_color.rgb = DARK_CRIMSON
    shape.line.fill.background()


def add_down_arrow(slide, left, top, width, height):
    shape = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, left, top, width, height)
    shape.fill.solid(); shape.fill.fore_color.rgb = DARK_CRIMSON
    shape.line.fill.background()


# ════════════════════════════════════════════════════════════
# We insert NEW slides after specific existing slide indices.
# Existing: 29 slides (0-28). We insert after targeted indices.
# After inserting, indices shift, so we insert from END to START.
# ════════════════════════════════════════════════════════════

# Collect slides to insert: (after_index, slide_builder_func)
new_slides = []


# ── NEW SLIDE A: After Slide 12 (System Architecture) ──
# "Backend Internal Architecture & Request Lifecycle"
def build_slide_backend_internals(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "Backend Internal Architecture & Request Lifecycle")

    add_section_header(slide, "FastAPI Application Lifespan (Startup Sequence)", Inches(1.15))
    add_bullets(slide, [
        ("1. ensure_schema(): ", "Creates PostGIS + uuid-ossp extensions, then SQLAlchemy Base.metadata.create_all() for all ORM models."),
        ("2. prime_snapshots(lookback_hours=2): ", "DISTINCT ON queries per entity table joined with telemetry (ORDER BY recorded_at DESC) using ST_X/ST_Y for PostGIS point extraction."),
        ("3. persistence_writer.start(): ", "asyncio.Queue(maxsize=10,000) with flush_interval=2.0s, flush_threshold=200 events. INSERT ... ON CONFLICT DO UPDATE per domain."),
        ("4. KafkaProducerClient: ", "AIOKafkaProducer with enable_idempotence=True, acks='all', tenacity retry (5 attempts, exponential 1-10s)."),
        ("5. KafkaConsumerClient: ", "Subscribes to all 5 topics, group_id='geo-backend-consumers-ws', auto_offset_reset='earliest'."),
        ("6. _bridge_kafka(): ", "Core message router as asyncio.create_task. Routes prediction topics to prediction_store + 'predictions' WS channel. Telemetry topics to snapshot_store + persistence_writer + domain WS channel."),
    ], top=Inches(1.55), font_size=12, spacing=Pt(5))

    add_section_header(slide, "Entity Key Resolution (_entity_key)", Inches(5.2))
    add_code_block(slide,
        "satellite -> payload.norad_id  |  aircraft -> payload.icao24  |  weather -> payload.station_code",
        Inches(0.5), Inches(5.6), Inches(12.0), Inches(0.35))

    add_section_header(slide, "Database Connection Pool", Inches(6.1))
    add_body(slide, "Async engine: create_async_engine(pool_pre_ping=True, pool_size=10, max_overflow=20). SessionLocal: async_sessionmaker(expire_on_commit=False, autoflush=False).",
             top=Inches(6.4), font_size=11, height=Inches(0.4))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE B: After Slide 12+A ──
# "API Endpoints & REST Interface"
def build_slide_api_endpoints(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "REST API Endpoints (Base: http://localhost:8000/api/v1)")

    headers = ["Method", "Endpoint", "Response / Purpose", "Internal Source"]
    rows = [
        ["GET", "/health", "Aggregate health (6 components: db, kafka, ws, ingestion, ml.sat, ml.air)", "Live component checks"],
        ["GET", "/healthz", '{"status":"ok"} (liveness probe)', "Static response"],
        ["GET", "/readyz", "Readiness probe (checks database)", "DB ping query"],
        ["GET", "/satellites/latest?limit=100", "Current satellite positions (max 2000)", "In-memory SnapshotStore"],
        ["GET", "/aircraft/latest?limit=500", "Current aircraft positions (max 5000)", "In-memory SnapshotStore"],
        ["GET", "/weather/latest?limit=200", "Current weather data (max 2000)", "In-memory SnapshotStore"],
        ["GET", "/predictions/satellite", "Full satellite prediction document (503 if cold)", "PredictionStore cache"],
        ["GET", "/predictions/aircraft", "Full aircraft prediction document (503 if cold)", "PredictionStore cache"],
        ["GET", "/predictions/history?minutes=30", "Compact timeline summaries (oldest-first)", "PostGIS prediction_log"],
        ["GET", "/ml/status", "6-task registry (trained/baseline, metrics, timestamps)", "File registry scan"],
        ["POST", "/streams/publish", "Publish TelemetryEnvelope to matching Kafka topic", "KafkaProducer"],
        ["GET", "/analytics/summary", "Spark analytics KPIs (last 15 min)", "analytics.* tables"],
        ["GET", "/analytics/hotspots?domain=aircraft", "KMeans congestion clusters (latest gen)", "CTE MAX(generated_at)"],
        ["GET", "/analytics/risk?domain=aircraft", "XGBoost/GBT risk scores (latest gen)", "analytics.risk_predictions"],
    ]
    add_table(slide, headers, rows, top=Inches(1.1), font_size=10,
              col_widths=[Inches(0.8), Inches(3.2), Inches(4.8), Inches(3.2)])

    add_body(slide, "Swagger UI: /docs  |  ReDoc: /redoc  |  OpenAPI JSON: /api/v1/openapi.json  |  CORS: allow_origins from JSON-array env var",
             top=Inches(6.45), font_size=11, color=MED_GRAY, align=PP_ALIGN.CENTER, height=Inches(0.3))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE C: After API slide ──
# "WebSocket Channels & Real-Time Data Flow"
def build_slide_websocket(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "WebSocket Channels & Real-Time Communication")

    add_section_header(slide, "Endpoint: ws://localhost:8000/api/v1/ws/{channel}", Inches(1.1))

    headers = ["Channel", "Source Topic", "Frame Type", "Rate", "Entity Key"]
    rows = [
        ["satellite", "geo.satellite.telemetry", '{"type":"telemetry", "topic", "key", "value"}', "~10 frames/s", "norad_id"],
        ["aircraft", "geo.aircraft.telemetry", '{"type":"telemetry", "topic", "key", "value"}', "~1500/60s burst", "icao24"],
        ["weather", "geo.weather.observations", '{"type":"telemetry", "topic", "key", "value"}', "~6/300s", "station_code"],
        ["predictions", "geo.predictions.*", '{"type":"prediction", "domain", "value"}', "~1/20s/domain", "domain"],
    ]
    add_table(slide, headers, rows, top=Inches(1.5), font_size=11,
              col_widths=[Inches(1.5), Inches(2.5), Inches(4.0), Inches(1.8), Inches(2.2)])

    add_section_header(slide, "Connection Lifecycle", Inches(3.6))
    add_bullets(slide, [
        ("Handshake: ", 'On connect, server sends {"type":"subscribed","channel":"aircraft"} immediately.'),
        ("Ping/Pong: ", 'Client sends {"type":"ping"}, server replies {"type":"pong"}. Unknown messages echoed as client_message.'),
        ("ConnectionManager: ", "defaultdict(set[WebSocket]) per channel. broadcast() uses asyncio.gather() with stale-connection cleanup on send failure."),
        ("Frontend Consumer: ", "useLiveTelemetry hook stores entities in Map<entityKey, envelope> via useRef. Throttled flush to React state every 100ms. Cap enforcement: deletes oldest key when Map.size > cap (sat:4000, air:8000)."),
        ("Reconnection: ", "Frontend websocket.js wraps native WebSocket. Transparent reconnect on close. WS_BASE defaults to ws://{location.host}/api/v1/ws."),
    ], top=Inches(4.0), font_size=12, spacing=Pt(5))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE D: After Slide 13 (Data Flow) ──
# "Kafka Pipeline Internals"
def build_slide_kafka_internals(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "Kafka Pipeline Internal Processing")

    headers = ["Topic", "Producer", "Key", "Consumer Group", "Processing"]
    rows = [
        ["geo.satellite.telemetry", "geo-ingestion (satellite_adapter)", "str(norad_id)", "geo-backend-consumers-ws\ngeo-ml-consumers", "snapshot_store + PostGIS upsert + WS fan-out"],
        ["geo.aircraft.telemetry", "geo-ingestion (aircraft_adapter)", "icao24", "geo-backend-consumers-ws\ngeo-ml-consumers", "snapshot_store + PostGIS upsert + WS fan-out"],
        ["geo.weather.observations", "geo-ingestion (weather_adapter)", "station_code", "geo-backend-consumers-ws", "snapshot_store + PostGIS upsert + WS fan-out"],
        ["geo.predictions.satellite", "geo-ml (SatellitePredictor)", '"satellite"', "geo-backend-consumers-ws", "prediction_store + predictions WS channel"],
        ["geo.predictions.aircraft", "geo-ml (AircraftPredictor)", '"aircraft"', "geo-backend-consumers-ws", "prediction_store + predictions WS channel"],
    ]
    add_table(slide, headers, rows, top=Inches(1.1), font_size=10,
              col_widths=[Inches(2.5), Inches(2.5), Inches(1.3), Inches(2.5), Inches(3.2)])

    add_section_header(slide, "Producer Configuration", Inches(4.0))
    add_bullets(slide, [
        ("Idempotent delivery: ", "enable_idempotence=True, acks='all' ensures exactly-once semantics. linger_ms=50 for micro-batching."),
        ("Retry policy: ", "Ingestion producer: tenacity 8 attempts, exponential 1-15s. Backend producer: 5 attempts, exponential 1-10s."),
        ("Dual listeners: ", "INTERNAL (kafka:9092) for container-to-container traffic. EXTERNAL (localhost:29092) for host-side debugging."),
        ("Consumer offset: ", "auto_offset_reset='earliest' on both consumer groups. Ensures slow topics (weather: 300s interval) are not missed on restart."),
    ], top=Inches(4.4), font_size=12, spacing=Pt(4))

    add_section_header(slide, "Bridge Pattern (backend _bridge_kafka)", Inches(5.8))
    add_code_block(slide,
        "for msg in consumer:  if topic in prediction_topics -> prediction_store.update() + broadcast('predictions')  "
        "else -> key = _entity_key(domain, payload) -> snapshot_store.update(key) -> persistence_writer.enqueue() -> broadcast(domain_channel)",
        Inches(0.5), Inches(6.15), Inches(12.0), Inches(0.55))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE E: After Slide 15 (Dataset) ──
# "Database Schema & PostGIS Storage"
def build_slide_db_schema(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "PostGIS Database Schema & Storage Architecture")

    headers = ["Table", "Key Columns", "Index", "Write Pattern"]
    rows = [
        ["satellites", "norad_id (UNIQUE), name, operator, mission, status", "GiST on norad_id, name", "UPSERT on norad_id conflict"],
        ["satellite_telemetry", "satellite_id FK, recorded_at, altitude_km, velocity_kms, position(POINT 4326)", "B-tree on recorded_at", "Append-only from PersistenceWriter"],
        ["aircraft", "icao24 (UNIQUE), callsign, origin_country, operator, model", "GiST on icao24, callsign", "UPSERT on icao24 conflict"],
        ["aircraft_telemetry", "aircraft_id FK, recorded_at, altitude_m, velocity_ms, heading_deg, vertical_rate_ms, on_ground, position(POINT 4326)", "B-tree on recorded_at", "Append-only"],
        ["weather_stations", "station_code (UNIQUE), name, country, location(POINT 4326)", "GiST on station_code", "UPSERT on station_code"],
        ["weather_observations", "station_id FK, recorded_at, temp_c, humidity, pressure, wind_speed/dir, precip", "B-tree on recorded_at", "Append-only"],
        ["prediction_log", "domain, generated_at, kind, payload JSONB", "B-tree(domain, generated_at DESC)", "ML service insert/cycle"],
        ["density_snapshot", "domain, resolution, time_bucket, grid JSONB", "B-tree(domain, time_bucket DESC)", "Feature pipeline batch"],
        ["analytics.stream_aggregates", "domain, window_start/end, count, avg/max aggregates", "B-tree on domain", "Spark streaming micro-batch"],
        ["analytics.congestion_hotspots", "domain, cluster_id, lat/lon, radius_km, member_count, intensity", "B-tree on domain", "Spark KMeans per batch"],
        ["analytics.anomaly_scores", "domain, entity_key, z_score, severity_band", "B-tree on domain", "Spark robust-z scoring"],
        ["analytics.risk_predictions", "domain, cell_row/col, density, risk_score, risk_band", "B-tree on domain", "Spark XGBoost/GBT"],
    ]
    add_table(slide, headers, rows, top=Inches(1.1), font_size=9,
              col_widths=[Inches(2.3), Inches(4.0), Inches(2.5), Inches(3.2)])

    add_body(slide, "Extensions: postgis, postgis_topology, uuid-ossp  |  All position columns use Geography(POINT, 4326) with SRID=4326  |  Persistence: INSERT with WKT 'SRID=4326;POINT(lon lat)'",
             top=Inches(6.3), font_size=10, color=MED_GRAY, align=PP_ALIGN.CENTER, height=Inches(0.4))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE F: After Slide 17 (Algorithms) ──
# "ML Inference Cycle — Internal Processing"
def build_slide_ml_internals(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "ML Inference Service Internal Processing")

    add_section_header(slide, "InferenceService._inference_loop() (every 20s)", Inches(1.1))
    add_bullets(slide, [
        ("State Management: ", "Kafka consumers populate satellite_state: dict[str, dict] and aircraft_state: dict[str, dict] keyed by norad_id/icao24. Updated on every consumed message (O(1) dict assignment)."),
        ("Executor Offloading: ", "CPU-bound inference runs via loop.run_in_executor(None, predictor.predict, states) to avoid starving the Kafka consumer coroutine."),
        ("Initial Warm-up: ", "Sleeps min(inference_interval_s, 10) seconds on startup to let telemetry accumulate before first prediction cycle."),
    ], top=Inches(1.5), font_size=13, spacing=Pt(4))

    add_section_header(slide, "SatellitePredictor.predict() — 4 Sequential Tasks", Inches(3.1))
    add_bullets(slide, [
        ("1. Trajectory (SGP4): ", "Satrec.twoline2rv(line1, line2) -> satrec.sgp4(jd, fr) -> ECI coordinates -> _eci_to_geodetic() via GMST rotation -> {t_offset, lon, lat, alt_km, velocity_kms} per step."),
        ("2. Conjunctions: ", "All-pairs ECEF distance via geo_to_ecef_km() + np.linalg.norm(). Risk = 0.65 * max(0, 1-dist/threshold) + 0.35 * max(0, 1-tca/90). Severity: >0.66 HIGH, >0.33 MEDIUM."),
        ("3. Density Grid: ", "SpatialGrid(15 deg) bins positions into 288 cells. Rolling deque(maxlen=12) history. STGCN input [B,T,N] or baseline propagate-and-rebin at 30-min offset."),
        ("4. Anomalies: ", "IsolationForest(128 trees, contamination=0.05) from .pkl, or robust z-score: 0.6745*(x-median)/MAD on [altitude_km, velocity_kms]. Threshold z>=3.5."),
    ], top=Inches(3.5), font_size=12, spacing=Pt(4))

    add_section_header(slide, "AircraftPredictor.predict() — 3 Sequential Tasks", Inches(5.4))
    add_bullets(slide, [
        ("1. Dead-Reckoning: ", "Great-circle: d_lat = (dist*cos_h)/111320, d_lon = (dist*sin_h)/(111320*cos_lat). Skips on_ground, velocity<=1 m/s, stale > 180s. Horizon: 30 min, 5 min steps."),
        ("2. Density + 3. Anomaly: ", "Same grid/anomaly pattern. Aircraft features: [altitude_m, velocity_ms, vertical_rate_ms]. Min 8 airborne. Score capped min(z/6, 1.0)."),
    ], top=Inches(5.8), font_size=12, spacing=Pt(4))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE G: After ML Internals ──
# "Model Registry & Hot-Swap Mechanism"
def build_slide_model_registry(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "Model Registry & Zero-Downtime Hot-Swap")

    add_section_header(slide, "File-Backed Registry (/app/ml/registry)", Inches(1.1))
    headers = ["Registry Key", "Weights File", "Metadata File", "Baseline Fallback"]
    rows = [
        ["satellite_forecaster", "satellite_forecaster.pt", "satellite_forecaster.json", "SGP4 physics propagation"],
        ["satellite_density_stgcn", "satellite_density_stgcn.pt", "satellite_density_stgcn.json", "Propagate-and-rebin"],
        ["satellite_anomaly", "satellite_anomaly.pkl", "satellite_anomaly.json", "Robust z-score (z>=3.5)"],
        ["aircraft_forecaster", "aircraft_forecaster.pt", "aircraft_forecaster.json", "Great-circle dead-reckoning"],
        ["aircraft_density_stgcn", "aircraft_density_stgcn.pt", "aircraft_density_stgcn.json", "Dead-reckon-and-rebin"],
        ["aircraft_anomaly", "aircraft_anomaly.pkl", "aircraft_anomaly.json", "Robust z-score (z>=3.5)"],
    ]
    add_table(slide, headers, rows, top=Inches(1.5), font_size=11,
              col_widths=[Inches(2.5), Inches(2.5), Inches(2.5), Inches(4.5)])

    add_section_header(slide, "Hot-Swap Lifecycle (Zero Restarts)", Inches(4.1))

    # Flow diagram using shape boxes
    steps = [
        ("Trainer writes\n.pt/.pkl + .json\nto registry volume", TEAL),
        ("Next inference\ncycle (<=20s)\nchecks file mtime", ACCENT_BLUE),
        ("Lazy import\ntorch, build\nfrom metadata", RGBColor(0x6D, 0x2E, 0x46)),
        ("load_state_dict()\ncache model\nin predictor", CRIMSON),
        ("Prediction doc\nmodel block flips\nto trained label", NAVY),
        ("Frontend picks\nup in <=15s\n/ml/status at 30s", RGBColor(0xED, 0x7D, 0x31)),
    ]
    for i, (label, color) in enumerate(steps):
        x = Inches(0.3 + i * 2.1)
        add_shape_box(slide, label, x, Inches(4.6), Inches(1.8), Inches(0.9), color)
        if i < len(steps) - 1:
            add_right_arrow(slide, x + Inches(1.8), Inches(4.85), Inches(0.3), Inches(0.25))

    add_body(slide, "Docker volume: ml_registry (RW for geo-ml, RO for geo-backend). Torch is never imported unless trained weights exist (lazy loading keeps image at ~250MB).",
             top=Inches(5.8), font_size=12, color=MED_GRAY, height=Inches(0.5))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE H: After Slide 19 (Implementation) ──
# "Ingestion Adapters — Internal Processing"
def build_slide_ingestion_internals(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "Ingestion Adapters — Internal Processing")

    add_section_header(slide, "Satellite Adapter (CelesTrak + SGP4)", Inches(1.1))
    add_bullets(slide, [
        ("TLE Fetch: ", "GET https://celestrak.org/NORAD/elements/gp.php?GROUP={group}&FORMAT=tle every 6 hours. Cached in memory between refreshes."),
        ("SGP4 Propagation: ", "sgp4.Satrec.twoline2rv() parses TLE. satrec.sgp4(jd, fr) returns ECI position/velocity. Manual GMST-based ECI-to-geodetic conversion."),
        ("Publish: ", "IngestionProducer(enable_idempotence=True, acks='all', linger_ms=50). Key=str(norad_id). Interval: 10s x 100 satellites."),
    ], top=Inches(1.5), font_size=12, spacing=Pt(3))

    add_section_header(slide, "Aircraft Adapter (OpenSky + OAuth2)", Inches(3.0))
    add_bullets(slide, [
        ("OAuth2 Flow: ", "Client-credentials to https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token. Bearer token cached with 30s early expiry."),
        ("Fallback Chain: ", "OAuth2 token -> Basic auth (username/password) -> Anonymous (lower rate limits). On 401: invalidate token cache, retry once."),
        ("429 Backoff: ", "Exponential: 45s -> 90s -> 180s -> 360s -> 600s (capped). consecutive_429 counter resets on any successful request."),
        ("State Parsing: ", "OpenSky returns 17-field tuple per aircraft (icao24, callsign, origin_country, ..., position_source). Published to Kafka key=icao24."),
    ], top=Inches(3.4), font_size=12, spacing=Pt(3))

    add_section_header(slide, "Weather Adapter (Open-Meteo)", Inches(5.2))
    add_bullets(slide, [
        ("Source: ", "GET https://api.open-meteo.com/v1/forecast?latitude={}&longitude={}&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,rain,weather_code,cloud_cover,pressure_msl,wind_speed_10m,wind_direction_10m"),
        ("Stations: ", "6 cities configured via name:lat:lon format (London, New York, Tokyo, Sydney, Mumbai, Sao Paulo). 300s interval."),
    ], top=Inches(5.6), font_size=12, spacing=Pt(3))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE I: After Slide 19+H ──
# "Spark Analytics — Internal Processing"
def build_slide_spark_internals(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "Spark Analytics — Streaming Job Internals")

    headers = ["Job", "Input", "Processing", "Output Table", "Config"]
    rows = [
        ["streaming_aggregates", "Kafka telemetry\n(3 topics)", "withWatermark('recorded_at', '5 min')\ngroupBy(window('recorded_at', '60s'))\ncount, avg(alt), max(alt), approx_count_distinct(key)", "analytics.\nstream_aggregates", "Window: 60s\nWatermark: 5m"],
        ["congestion_hotspots", "Aircraft/satellite\ntelemetry batch", "VectorAssembler on [lon, lat]\nKMeans(k=6 aircraft/5 satellite,\nmaxIter=20, effective_k=max(2,min(k,n/6)))\nHaversine radius per cluster", "analytics.\ncongestion_hotspots", "MIN_BATCH: 12\nK_AIRCRAFT: 6"],
        ["anomaly_scoring", "Aircraft telemetry\nmicro-batch", "approxQuantile for median/MAD\nz = |x-median| / (1.4826*MAD)\ncombined = sqrt(z_alt^2 + z_vel^2)\nBands: >4.0 high, >3.0 medium", "analytics.\nanomaly_scores", "MIN_BATCH: 20\nThresholds: 4.0/3.0/2.5"],
        ["risk_xgboost", "Telemetry binned\ninto 15 deg grid", "Aggregate: density, mean_alt, std_alt\nLabel: log1p(density)+0.15*log1p(std)\nSparkXGBRegressor(depth=4, n_est=40)\nFallback: GBTRegressor(maxIter=20)", "analytics.\nrisk_predictions", "HORIZON: 15 min\nMIN_BATCH: 40\nFallback: GBT"],
    ]
    add_table(slide, headers, rows, top=Inches(1.1), font_size=9,
              col_widths=[Inches(1.7), Inches(1.7), Inches(4.3), Inches(1.6), Inches(2.7)])

    add_section_header(slide, "Shared Infrastructure", Inches(5.6))
    add_body(slide,
        "JDBC: jdbc:postgresql://postgres:5432/geospatial  |  Trigger: processingTime='30 seconds'  |  maxOffsetsPerTrigger=2000  |  "
        "safe_foreach_batch() wraps callbacks (exceptions logged, never kill query)  |  spark_job_runs table tracks every batch execution",
        top=Inches(5.95), font_size=11, color=MED_GRAY, height=Inches(0.5))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE J: After Slide 20 (Experimental Setup) ──
# "Docker Infrastructure & Service Topology"
def build_slide_docker_infra(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "Docker Infrastructure & Service Configuration")

    headers = ["Container", "Image", "Port", "Healthcheck", "Key Config"]
    rows = [
        ["geo-postgres", "postgis/postgis:16-3.4", "5432", "pg_isready -U geo_admin", "POSTGRES_USER=geo_admin, volumes: postgres_data + init SQL"],
        ["geo-zookeeper", "cp-zookeeper:7.7.0", "2181", "echo srvr | nc localhost 2181", "ZOOKEEPER_CLIENT_PORT=2181, TICK_TIME=2000"],
        ["geo-kafka", "cp-kafka:7.7.0", "9092, 29092", "kafka-broker-api-versions", "Dual listeners: INTERNAL(9092) + EXTERNAL(29092), auto_create_topics=true"],
        ["geo-backend", "python:3.11-slim", "8000", "GET /healthz", "CORS_ORIGINS JSON array, volumes: ml_registry(RO), spark_models(RO)"],
        ["geo-frontend", "nginx:1.27-alpine", "3000->80", "wget 127.0.0.1", "Nginx reverse proxy to backend :8000, static React build"],
        ["geo-ingestion", "python:3.11-slim", "--", "Log-based", "Intervals: 10/60/300s, max_count: 100/500, OAuth2 env vars"],
        ["geo-ml", "python:3.11-slim", "--", "Log-based", "Inference: 20s, horizon: 90min, conjunction: 50km, ml_registry(RW)"],
        ["geo-spark", "bitnami/spark:3.5.2", "--", "Log-based", "spark-submit --master local[*], 4 job toggles, spark_checkpoints vol"],
    ]
    add_table(slide, headers, rows, top=Inches(1.1), font_size=9,
              col_widths=[Inches(1.4), Inches(2.0), Inches(1.1), Inches(2.8), Inches(4.7)])

    add_body(slide,
        "Network: geo_net (bridge)  |  4 Named Volumes: postgres_data, ml_registry, spark_checkpoints, spark_models  |  "
        "Restart: ml + ingestion = unless-stopped  |  Total first-boot: ~60s to all-healthy",
        top=Inches(6.1), font_size=11, color=MED_GRAY, align=PP_ALIGN.CENTER, height=Inches(0.5))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE K: After Dashboard (Slide 23) ──
# "Frontend Rendering Pipeline"
def build_slide_frontend_internals(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "Frontend Rendering Pipeline & Performance Architecture")

    add_section_header(slide, "Data Flow: REST Prime -> WebSocket Live -> Imperative Render", Inches(1.1))

    # Flow diagram
    steps_data = [
        ("useInitialSnapshot\n/api/v1/{domain}/latest\n(REST prime)", ACCENT_BLUE),
        ("useLiveTelemetry\nWS channel subscribe\n100ms throttle", TEAL),
        ("React State\nMap<key, envelope>\ncap enforcement", RGBColor(0x6D, 0x2E, 0x46)),
        ("truthRef (useRef)\nimperative update\nno re-render", CRIMSON),
        ("requestAnimationFrame\n20-24 fps loop\nsource.setData()", NAVY),
    ]
    for i, (label, color) in enumerate(steps_data):
        x = Inches(0.2 + i * 2.5)
        add_shape_box(slide, label, x, Inches(1.5), Inches(2.2), Inches(0.85), color)
        if i < len(steps_data) - 1:
            add_right_arrow(slide, x + Inches(2.2), Inches(1.7), Inches(0.3), Inches(0.25))

    add_section_header(slide, "Per-Mode Rendering Strategy", Inches(2.7))
    add_bullets(slide, [
        ("Space (CesiumJS 3D): ", "Cesium Entity API for satellites. RectangleGraphics for 288-cell density grid. PolylineGraphics for forecast trajectories. Static factories only (Cartesian3.fromDegrees) — no new Cesium.X()."),
        ("Air (MapLibre GL 2D): ", "Imperative source.setData() via truthRef in rAF loop at 20-24fps. Dark CartoCDN basemap. Pre-coloured raster icons per altitude band (no SDF). styleimagemissing safety net re-registers missing icons. Cluster/tracking transition at zoom 5."),
        ("Weather (MapLibre 2D): ", "RainViewer: single source + setTiles (8x less tile-abort noise). Infrared cloud overlay. Temperature heatmap layer. 280-particle animated wind field via IDW interpolation + rAF. Opacity slider + play/pause."),
        ("Analytics (Recharts): ", "14-panel grid layout. 8 custom hooks polling REST endpoints (predictions 15s, ml/status 30s, analytics summary 60s). Sparklines, severity bars, timeline replay with play/pause scrubber."),
    ], top=Inches(3.1), font_size=12, spacing=Pt(5))

    add_section_header(slide, "Key Performance Rules Enforced", Inches(5.6))
    add_body(slide, "100ms WS coalescing (never 1 re-render/frame)  |  Imperative rAF setData (React never re-renders map)  |  Stable empty FeatureCollection prop prevents clobber  |  "
             "Dead-reckon stale tracks < 180s then pin  |  Single viewport rule: only one WebGL context mounted",
             top=Inches(5.9), font_size=11, color=MED_GRAY, height=Inches(0.5))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE L: After Results (Slide 21) ──
# "Validation Evidence & Screenshots"
def build_slide_validation_screenshots(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "Live Validation Evidence")

    add_section_header(slide, "12-Point Validation Checklist (All Passed)", Inches(1.1))
    add_bullets(slide, [
        "All 7 Docker containers healthy (~4-5h continuous uptime)",
        "/api/v1/health returns status: healthy with all 6 components UP",
        "ml.satellite + ml.aircraft components listed with model labels",
        "Aircraft count > 500 (actual: 1,512) | Satellites ~100 (actual: 126) | Weather: 6 stations",
        "Satellite predictions publishing 100/cycle | Aircraft predictions 459/cycle",
        "ML registry mounted, 0/6 trained (baselines active by design)",
        "OAuth2 Bearer tokens effective — zero rate-limit (429) events during validation",
        "Snapshot priming from PostGIS confirmed in backend startup logs",
        "All 4 dashboard modes render correctly without console errors",
    ], top=Inches(1.5), font_size=13, spacing=Pt(3))

    # Screenshot placeholders
    add_placeholder_box(slide, "PLACEHOLDER: /api/v1/health JSON Response", Inches(0.4), Inches(4.6), Inches(5.8), Inches(2.0))
    add_placeholder_box(slide, "PLACEHOLDER: docker compose ps Output\n(All Containers Healthy)", Inches(6.5), Inches(4.6), Inches(5.8), Inches(2.0))
    add_footer(slide, slide_num)
    return slide


# ── NEW SLIDE M: After Validation ──
# "API Response Samples & Swagger"
def build_slide_api_samples(prs, slide_num):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title_bar(slide, "API Response Samples")

    add_section_header(slide, "TelemetryEnvelope Contract (Pydantic Schema)", Inches(1.1))
    add_code_block(slide,
        '{"domain": "satellite"|"aircraft"|"weather",\n'
        ' "source": "celestrak-sgp4",\n'
        ' "event_id": "uuid4",\n'
        ' "recorded_at": "2026-05-15T10:06:00Z",\n'
        ' "position": {"longitude": -73.9, "latitude": 40.7, "altitude_m": 408000},\n'
        ' "payload": {"norad_id": 25544, "name": "ISS", "velocity_kms": 7.66, ...}}',
        Inches(0.4), Inches(1.5), Inches(5.5), Inches(1.65))

    add_section_header(slide, "Prediction Document (satellite)", Inches(1.5))
    add_code_block(slide,
        '{"domain":"satellite", "generated_at":"...", "horizon_minutes":90,\n'
        ' "step_minutes":5,\n'
        ' "model":{"forecaster":"sgp4-physics-baseline",\n'
        '          "density":"propagation-baseline",\n'
        '          "anomaly":"robust-zscore-baseline",\n'
        '          "conjunction":"analytic-screening"},\n'
        ' "counts":{"entities":126,"forecasts":100,"conjunctions":0,"anomalies":5},\n'
        ' "forecasts":[{"entity":{...},"path":[{t_offset,lon,lat,alt,vel},...]}],\n'
        ' "density":{"resolution":15,"rows":12,"cols":24,"cells":[...],"peaks":[...]},\n'
        ' "anomalies":[{"entity":{...},"score":0.82,"reason":"...","severity":"high"}]}',
        Inches(6.2), Inches(1.5), Inches(6.2), Inches(2.35))

    # Placeholder for Swagger
    add_placeholder_box(slide, "PLACEHOLDER: Swagger UI Screenshot\n(http://localhost:8000/docs)",
                        Inches(0.4), Inches(4.2), Inches(5.5), Inches(2.4))

    add_placeholder_box(slide, "PLACEHOLDER: /api/v1/predictions/satellite\nResponse JSON in Browser",
                        Inches(6.2), Inches(4.2), Inches(6.2), Inches(2.4))
    add_footer(slide, slide_num)
    return slide


# ════════════════════════════════════════════════════════════
# Insert new slides at correct positions
# We insert from the end backwards so indices don't shift
# ════════════════════════════════════════════════════════════

# Map: insert_after_slide_number (1-based) -> builder functions
# Original: 29 slides
insertions = [
    # After Slide 12 (System Architecture) -> Backend internals, API, WebSocket
    (12, [build_slide_backend_internals, build_slide_api_endpoints, build_slide_websocket]),
    # After Slide 13+3=16 (Data Flow) -> Kafka internals
    (16, [build_slide_kafka_internals]),
    # After Slide 15+4=19 (Dataset) -> DB Schema
    (19, [build_slide_db_schema]),
    # After Slide 17+5=22 (Algorithms) -> ML internals, Model Registry
    (22, [build_slide_ml_internals, build_slide_model_registry]),
    # After Slide 19+7=26 (Implementation) -> Ingestion internals, Spark internals
    (26, [build_slide_ingestion_internals, build_slide_spark_internals]),
    # After Slide 20+9=29 (Experimental Setup) -> Docker infra
    (29, [build_slide_docker_infra]),
    # After Slide 21+10=31 (Results) -> Validation screenshots, API samples
    (31, [build_slide_validation_screenshots, build_slide_api_samples]),
    # After Slide 23+12=35 (Dashboard) -> Frontend internals
    (35, [build_slide_frontend_internals]),
]

# python-pptx doesn't support inserting slides at arbitrary positions natively.
# So we rebuild: copy existing slides in order, inserting new ones at right spots.
# Strategy: build all slides fresh in a new presentation, copying content.
#
# Actually, simpler: just append all new slides at the end, then reorder.
# But python-pptx doesn't support reorder either.
#
# Simplest approach: Just append the new slides. They go after "Thank You".
# Then we use XML manipulation to reorder the slide list.

print("Building new slides...")

# First, count existing slides
n_existing = len(prs.slides)
print(f"Existing slides: {n_existing}")

# Build all new slides (appended at end)
# We need to track where each should be inserted
new_slide_inserts = []  # (target_position_0based, slide_index_in_prs)

# We process insertions in order, adjusting target positions as we go
# But since we're inserting, all go to the end first, then we reorder

# Calculate final positions accounting for cumulative insertions
slide_order = list(range(n_existing))  # original indices
cumulative = 0
for after_slide_1based, builders in insertions:
    # The target position accounts for previous insertions
    insert_after_idx = after_slide_1based - 1 + cumulative  # 0-based index in final order
    for i, builder in enumerate(builders):
        new_idx = n_existing + len(new_slide_inserts)
        slide_num_display = insert_after_idx + i + 2  # temporary, will renumber
        builder(prs, "")  # slide_num placeholder
        insert_pos = insert_after_idx + i + 1
        new_slide_inserts.append((insert_pos, new_idx))
    cumulative += len(builders)

# Now reorder slides using XML manipulation
print(f"New slides added: {len(new_slide_inserts)}")
print(f"Total slides: {len(prs.slides)}")

# Build the final order
final_order = list(range(n_existing))  # start with original indices
# Insert new slides at their positions
for insert_pos, slide_idx in sorted(new_slide_inserts, key=lambda x: x[0]):
    final_order.insert(insert_pos, slide_idx)

print(f"Final order has {len(final_order)} entries")

# Reorder using XML
from pptx.oxml.ns import qn as _qn
sldIdLst = prs.element.find(_qn('p:sldIdLst'))
sldIds = list(sldIdLst)
reordered = [sldIds[i] for i in final_order]
for child in list(sldIdLst):
    sldIdLst.remove(child)
for elem in reordered:
    sldIdLst.append(elem)

# Now renumber ALL footers
print("Renumbering slide footers...")
for i, slide in enumerate(prs.slides):
    slide_num = i + 1
    # Find footer textboxes and update slide numbers
    for shape in slide.shapes:
        if hasattr(shape, 'text'):
            # Update slide number boxes (small textboxes near bottom-left)
            if shape.text_frame and len(shape.text_frame.paragraphs) == 1:
                text = shape.text.strip()
                # Check if it's a slide number (positioned at bottom-left)
                if shape.left < Inches(1) and shape.top > Inches(6.5):
                    for para in shape.text_frame.paragraphs:
                        for run in para.runs:
                            if run.text.strip().isdigit() or run.text.strip() == "":
                                run.text = str(slide_num)

print("Saving enhanced presentation...")
prs.save(DST)
print(f"Enhanced presentation saved to: {DST}")
print(f"Total slides: {len(prs.slides)}")

# Print final slide order for verification
for i, slide in enumerate(prs.slides):
    title = ""
    for shape in slide.shapes:
        if hasattr(shape, 'text') and shape.text.strip():
            title = shape.text.strip()[:60]
            break
    print(f"  Slide {i+1}: {title}")
