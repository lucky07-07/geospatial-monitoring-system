"""
Simplify slides 23, 27, 28, 30 — remove code-heavy content,
replace with clean visual flows and plain-English explanations.
ONLY touches these 4 slides. Everything else untouched.
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

CRIMSON     = RGBColor(0xB8, 0x11, 0x4F)
DARK_CRIMSON= RGBColor(0xA4, 0x12, 0x3F)
WHITE       = RGBColor(0xFF, 0xFF, 0xFF)
DARK_GRAY   = RGBColor(0x33, 0x33, 0x33)
MED_GRAY    = RGBColor(0x66, 0x66, 0x66)
ACCENT_BLUE = RGBColor(0x44, 0x72, 0xC4)
TEAL        = RGBColor(0x0D, 0x94, 0x88)
NAVY        = RGBColor(0x0A, 0x11, 0x28)
BERRY       = RGBColor(0x6D, 0x2E, 0x46)
ORANGE      = RGBColor(0xED, 0x7D, 0x31)
GREEN       = RGBColor(0x37, 0x86, 0x40)
PURPLE      = RGBColor(0x5A, 0x3E, 0x8A)

FONT_TITLE = "Georgia"
FONT_BODY  = "Times New Roman"

SRC = r"D:\M.TECH\SEM-2\BD\Project\docs\Project_Final_Presentation_v2.pptx"
prs = Presentation(SRC)


# ── Helpers ─────────────────────────────────────────────────────────────────

def clear_slide(slide):
    """Remove all shapes above the footer area (top < 6300000 EMU)."""
    sp_tree = slide.shapes._spTree
    to_remove = [s._element for s in slide.shapes if s.top < Emu(6300000)]
    for elem in to_remove:
        sp_tree.remove(elem)


def add_title(slide, text):
    tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.46), Inches(12.0), Inches(0.56))
    tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; r = p.add_run()
    r.text = text; r.font.name = FONT_TITLE
    r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = DARK_CRIMSON


def add_subtitle(slide, text, top):
    tb = slide.shapes.add_textbox(Inches(0.5), top, Inches(12.0), Inches(0.35))
    tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; r = p.add_run()
    r.text = text; r.font.name = FONT_TITLE
    r.font.size = Pt(17); r.font.bold = True; r.font.color.rgb = DARK_CRIMSON


def add_text(slide, text, left, top, width, height, size=13,
             color=None, bold=False, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = text
    r.font.name = FONT_BODY; r.font.size = Pt(size)
    r.font.bold = bold; r.font.color.rgb = color or DARK_GRAY
    return tb


def add_box(slide, label, left, top, width, height, fill_color, font_size=11):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid(); shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    tf = shape.text_frame; tf.word_wrap = True
    tf.margin_left = Pt(4); tf.margin_right = Pt(4)
    tf.margin_top = Pt(3); tf.margin_bottom = Pt(3)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label
    r.font.name = FONT_BODY; r.font.size = Pt(font_size)
    r.font.bold = True; r.font.color.rgb = WHITE
    return shape


def add_arrow_right(slide, left, top, w=Inches(0.25), h=Inches(0.25)):
    s = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, left, top, w, h)
    s.fill.solid(); s.fill.fore_color.rgb = DARK_CRIMSON
    s.line.fill.background()


def add_arrow_down(slide, left, top, w=Inches(0.28), h=Inches(0.28)):
    s = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, left, top, w, h)
    s.fill.solid(); s.fill.fore_color.rgb = DARK_CRIMSON
    s.line.fill.background()


def add_bullets(slide, items, left, top, width, height, size=13, spacing=Pt(5)):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame; tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = spacing
        pPr = p._p.get_or_add_pPr()
        for ch in list(pPr):
            if 'buNone' in ch.tag or 'buChar' in ch.tag:
                pPr.remove(ch)
        pPr.append(pPr.makeelement(qn('a:buChar'), {'char': '•'}))
        if isinstance(item, tuple):
            r1 = p.add_run(); r1.text = item[0]
            r1.font.name = FONT_BODY; r1.font.size = Pt(size)
            r1.font.bold = True; r1.font.color.rgb = DARK_GRAY
            r2 = p.add_run(); r2.text = item[1]
            r2.font.name = FONT_BODY; r2.font.size = Pt(size)
            r2.font.color.rgb = DARK_GRAY
        else:
            r = p.add_run(); r.text = item
            r.font.name = FONT_BODY; r.font.size = Pt(size)
            r.font.color.rgb = DARK_GRAY


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 23 — ML Inference Service Internal Processing
# Simplify: 20-second loop + what each predictor does (no function signatures)
# ════════════════════════════════════════════════════════════════════════════
print("Rebuilding Slide 23...")
slide23 = prs.slides[22]   # 0-indexed
clear_slide(slide23)

add_title(slide23, "ML Inference — How Predictions Are Made Every 20 Seconds")

# ── Inference loop ──────────────────────────────────────────
add_subtitle(slide23, "The 20-Second Inference Cycle", Inches(1.1))

loop_steps = [
    ("Wait 10s at\nStartup\n(let data arrive)", NAVY),
    ("Read all\nLive State\n(satellite + air)", ACCENT_BLUE),
    ("Run Satellite\nPredictor\n(CPU executor)", TEAL),
    ("Run Aircraft\nPredictor\n(CPU executor)", TEAL),
    ("Publish\nResults\nto Kafka", CRIMSON),
    ("Sleep\n20 seconds\nthen repeat", BERRY),
]
for i, (label, color) in enumerate(loop_steps):
    x = Inches(0.25 + i * 2.13)
    add_box(slide23, label, x, Inches(1.55), Inches(1.9), Inches(0.85), color, font_size=10)
    if i < len(loop_steps) - 1:
        add_arrow_right(slide23, x + Inches(1.9), Inches(1.9), Inches(0.2), Inches(0.2))

add_text(slide23,
    "CPU-bound inference runs in a thread-pool executor so it never blocks the Kafka consumer. "
    "On startup, the loop waits 10 seconds for enough telemetry to arrive before making its first prediction.",
    Inches(0.5), Inches(2.6), Inches(12.2), Inches(0.45), size=12, color=MED_GRAY)

# ── Satellite predictor ─────────────────────────────────────
add_subtitle(slide23, "SatellitePredictor — 4 Tasks Per Cycle", Inches(3.2))

sat_tasks = [
    ("Trajectory\nForecast\n(SGP4 orbit\nphysics)", TEAL),
    ("Conjunction\nRisk\n(pair-wise\nproximity)", CRIMSON),
    ("Density Grid\n(288-cell\n15 deg map)", ACCENT_BLUE),
    ("Anomaly\nDetection\n(z-score /\nIsol. Forest)", BERRY),
]
for i, (label, color) in enumerate(sat_tasks):
    x = Inches(0.4 + i * 3.1)
    add_box(slide23, label, x, Inches(3.7), Inches(2.6), Inches(1.0), color, font_size=11)
    if i < len(sat_tasks) - 1:
        add_arrow_right(slide23, x + Inches(2.6), Inches(4.1), Inches(0.45), Inches(0.25))

# ── Aircraft predictor ──────────────────────────────────────
add_subtitle(slide23, "AircraftPredictor — 3 Tasks Per Cycle", Inches(4.9))

air_tasks = [
    ("Trajectory\nForecast\n(Dead-Reckoning\ngreat-circle)", TEAL),
    ("Density Grid\n(288-cell\n15 deg map)", ACCENT_BLUE),
    ("Anomaly\nDetection\n(Robust\nz-score)", BERRY),
]
for i, (label, color) in enumerate(air_tasks):
    x = Inches(0.8 + i * 4.0)
    add_box(slide23, label, x, Inches(5.4), Inches(3.3), Inches(1.0), color, font_size=11)
    if i < len(air_tasks) - 1:
        add_arrow_right(slide23, x + Inches(3.3), Inches(5.85), Inches(0.55), Inches(0.25))

add_text(slide23,
    "Dead-reckoning skips aircraft that are on ground, stationary, or have stale data (>180s). "
    "Minimum 8 airborne aircraft needed before anomaly scoring activates.",
    Inches(0.5), Inches(6.55), Inches(12.2), Inches(0.4), size=12, color=MED_GRAY)


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 27 — Ingestion Adapters Internal Processing
# Simplify: 3 adapters as clean flows — no raw URLs, no function names
# ════════════════════════════════════════════════════════════════════════════
print("Rebuilding Slide 27...")
slide27 = prs.slides[26]   # 0-indexed
clear_slide(slide27)

add_title(slide27, "Data Ingestion — Three Live Sources, Always Running")

# ── Satellite adapter ───────────────────────────────────────
add_subtitle(slide27, "Satellite Adapter  (CelesTrak + SGP4 Orbit Propagation)", Inches(1.1))

sat_steps = [
    ("Fetch TLE\nFile from\nCelesTrak\nevery 6 hours", TEAL),
    ("SGP4\nPropagation\nPosition at\nnext 10s tick", ACCENT_BLUE),
    ("Convert to\nLon/Lat/Alt\n(GMST rotation)", NAVY),
    ("Publish to\nKafka\n100 satellites\nevery 10s", CRIMSON),
]
for i, (label, color) in enumerate(sat_steps):
    x = Inches(0.3 + i * 3.15)
    add_box(slide27, label, x, Inches(1.55), Inches(2.65), Inches(0.95), color, font_size=11)
    if i < len(sat_steps) - 1:
        add_arrow_right(slide27, x + Inches(2.65), Inches(1.95), Inches(0.45), Inches(0.22))

# ── Aircraft adapter ────────────────────────────────────────
add_subtitle(slide27, "Aircraft Adapter  (OpenSky Network + OAuth2)", Inches(2.7))

air_steps = [
    ("Get OAuth2\nBearer Token\n(cached, auto-\nrefreshed)", TEAL),
    ("Fetch Live\nFlight Data\n(500-1500\naircraft)", ACCENT_BLUE),
    ("Rate-limited?\nExponential\nBackoff\n45s -> 600s", ORANGE),
    ("Publish to\nKafka\nevery 60s", CRIMSON),
]
for i, (label, color) in enumerate(air_steps):
    x = Inches(0.3 + i * 3.15)
    add_box(slide27, label, x, Inches(3.15), Inches(2.65), Inches(0.95), color, font_size=11)
    if i < len(air_steps) - 1:
        add_arrow_right(slide27, x + Inches(2.65), Inches(3.55), Inches(0.45), Inches(0.22))

# ── Weather adapter ─────────────────────────────────────────
add_subtitle(slide27, "Weather Adapter  (Open-Meteo, No API Key Required)", Inches(4.3))

wea_steps = [
    ("6 Global\nCity Stations\nLondon, NY,\nTokyo, etc.", GREEN),
    ("Fetch Current\nConditions\n(temp, wind,\nrain, pressure)", TEAL),
    ("Convert to\nTelemetry\nEnvelope", NAVY),
    ("Publish to\nKafka\nevery 5 minutes", CRIMSON),
]
for i, (label, color) in enumerate(wea_steps):
    x = Inches(0.3 + i * 3.15)
    add_box(slide27, label, x, Inches(4.8), Inches(2.65), Inches(0.9), color, font_size=11)
    if i < len(wea_steps) - 1:
        add_arrow_right(slide27, x + Inches(2.65), Inches(5.2), Inches(0.45), Inches(0.22))

add_text(slide27,
    "All three adapters are independent async processes. If OpenSky blocks with HTTP 429, "
    "the aircraft adapter backs off automatically — satellite and weather continue unaffected.",
    Inches(0.5), Inches(5.9), Inches(12.2), Inches(0.5), size=12, color=MED_GRAY)


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 28 — Spark Analytics Streaming Job Internals
# Simplify: 4 job boxes with plain descriptions, remove JDBC/code details
# ════════════════════════════════════════════════════════════════════════════
print("Rebuilding Slide 28...")
slide28 = prs.slides[27]   # 0-indexed
clear_slide(slide28)

add_title(slide28, "Spark Analytics — 4 Streaming Jobs Running in Parallel")

add_text(slide28,
    "PySpark Structured Streaming reads from Kafka every 30 seconds, processes incoming telemetry, "
    "and writes results to the analytics schema in PostGIS.",
    Inches(0.5), Inches(1.1), Inches(12.2), Inches(0.45), size=14, color=DARK_GRAY)

# 4 job cards — 2 x 2 grid layout
jobs = [
    (
        "Stream Aggregates",
        ACCENT_BLUE,
        [
            "Input: All 3 Kafka telemetry topics",
            "Groups data into 60-second time windows",
            "Calculates: entity count, avg altitude,",
            "  avg speed — per domain, per window",
            "Output: analytics.stream_aggregates",
        ]
    ),
    (
        "Congestion Hotspots",
        TEAL,
        [
            "Input: Aircraft + satellite position batches",
            "KMeans clustering (k=6 for aircraft, k=5 for satellites)",
            "Finds top geographic density zones",
            "Useful for airspace/orbital congestion analysis",
            "Output: analytics.congestion_hotspots",
        ]
    ),
    (
        "Anomaly Scoring",
        BERRY,
        [
            "Input: Aircraft telemetry micro-batches",
            "Robust z-score using median + MAD (outlier-resistant)",
            "Flags unusual altitude, speed, or climb rate",
            "Thresholds: 4.0 / 3.0 / 2.5 sigma",
            "Output: analytics.anomaly_scores",
        ]
    ),
    (
        "Risk Prediction (XGBoost)",
        CRIMSON,
        [
            "Input: Telemetry binned into 15-degree grid cells",
            "Features: density, mean altitude, altitude spread",
            "XGBoost Regressor predicts risk 15 min ahead",
            "Falls back to Gradient Boosted Trees (GBT) if needed",
            "Output: analytics.risk_predictions",
        ]
    ),
]

card_positions = [
    (Inches(0.3), Inches(1.75)),
    (Inches(6.4), Inches(1.75)),
    (Inches(0.3), Inches(4.2)),
    (Inches(6.4), Inches(4.2)),
]

for (label, color, bullets), (cx, cy) in zip(jobs, card_positions):
    # Header box
    add_box(slide28, label, cx, cy, Inches(5.8), Inches(0.45), color, font_size=13)
    # Bullet text below header
    tb = slide28.shapes.add_textbox(cx, cy + Inches(0.48), Inches(5.8), Inches(1.9))
    tf = tb.text_frame; tf.word_wrap = True
    for i, bullet in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(2)
        pPr = p._p.get_or_add_pPr()
        for ch in list(pPr):
            if 'buNone' in ch.tag or 'buChar' in ch.tag:
                pPr.remove(ch)
        pPr.append(pPr.makeelement(qn('a:buChar'), {'char': '•'}))
        r = p.add_run(); r.text = bullet
        r.font.name = FONT_BODY; r.font.size = Pt(12)
        r.font.color.rgb = DARK_GRAY

# Bottom bar: key shared config — plain English
add_text(slide28,
    "All 4 jobs share:  30-second trigger interval  |  Fault-tolerant (exceptions logged, never crash the stream)  |  Results stored in PostGIS analytics.* schema  |  Job health tracked in spark_job_runs table",
    Inches(0.5), Inches(6.1), Inches(12.2), Inches(0.45), size=12,
    bold=False, color=DARK_CRIMSON, align=PP_ALIGN.CENTER)


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 30 — Docker Infrastructure & Service Configuration
# Simplify: 7-service visual layout — no env-var tables, no raw config strings
# ════════════════════════════════════════════════════════════════════════════
print("Rebuilding Slide 30...")
slide30 = prs.slides[29]   # 0-indexed
clear_slide(slide30)

add_title(slide30, "Docker Stack — 7 Services, One Command to Start")

add_text(slide30,
    "The entire platform runs with  docker compose up  — all 7 services start and reach 'healthy' in under 60 seconds.",
    Inches(0.5), Inches(1.1), Inches(12.2), Inches(0.4), size=14, color=DARK_GRAY)

# ── Row 1: Foundation layer ────────────────────────────────
add_subtitle(slide30, "Layer 1 — Data Foundation  (starts first)", Inches(1.65))

foundation = [
    ("geo-postgres\nPostgreSQL 16 + PostGIS 3.4\nStores all telemetry + ML results", NAVY),
    ("geo-zookeeper\nApache ZooKeeper\nKafka cluster coordinator", RGBColor(0x55, 0x44, 0x00)),
    ("geo-kafka\nApache Kafka 7.7\nMessage bus for all live data", RGBColor(0x22, 0x55, 0x22)),
]
for i, (label, color) in enumerate(foundation):
    x = Inches(0.4 + i * 4.2)
    add_box(slide30, label, x, Inches(2.05), Inches(3.6), Inches(0.85), color, font_size=10)
    if i < len(foundation) - 1:
        add_arrow_right(slide30, x + Inches(3.6), Inches(2.4), Inches(0.55), Inches(0.22))

# ── Row 2: Application layer ───────────────────────────────
add_subtitle(slide30, "Layer 2 — Application Services  (start after Kafka is ready)", Inches(3.1))

apps = [
    ("geo-backend\nFastAPI + WebSocket\nREST API :8000", CRIMSON),
    ("geo-ingestion\nLive data from\nCelesTrak / OpenSky / Open-Meteo", TEAL),
    ("geo-ml\nPyTorch Inference\nPublishes predictions every 20s", BERRY),
    ("geo-spark\nPySpark Analytics\n4 streaming jobs, writes PostGIS", ACCENT_BLUE),
]
for i, (label, color) in enumerate(apps):
    x = Inches(0.3 + i * 3.1)
    add_box(slide30, label, x, Inches(3.5), Inches(2.65), Inches(0.85), color, font_size=10)

# ── Row 3: Frontend ────────────────────────────────────────
add_text(slide30, "geo-frontend  (Nginx + React build, serves on port 3000, proxies API calls to geo-backend)",
         Inches(0.5), Inches(4.55), Inches(12.2), Inches(0.35), size=12, color=DARK_GRAY)

# ── Key facts strip ────────────────────────────────────────
fact_boxes = [
    ("7 Containers\nAll in one\ndocker-compose.yml", NAVY),
    ("4 Shared\nVolumes\n(DB, ML weights,\nSpark state)", TEAL),
    ("geo_net\nBridge Network\n(internal\ncommunication)", ACCENT_BLUE),
    ("~60 Seconds\nFull startup\nto all-healthy", GREEN),
    ("Auto Restart\nML + Ingestion\nrestart on crash", CRIMSON),
]
for i, (label, color) in enumerate(fact_boxes):
    x = Inches(0.3 + i * 2.42)
    add_box(slide30, label, x, Inches(5.05), Inches(2.1), Inches(0.95), color, font_size=10)


# ── Save ────────────────────────────────────────────────────────────────────
OUT = r"D:\M.TECH\SEM-2\BD\Project\docs\Project_Final_Presentation_v3.pptx"
prs.save(OUT)
print(f"\nDone! Saved to {OUT}")
print("Only slides 23, 27, 28, 30 were modified. All other 38 slides untouched.")
