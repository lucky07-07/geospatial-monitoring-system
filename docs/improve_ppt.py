"""
Comprehensive PPT improvement — storytelling, flow, duplication, simplification.
Works on v2.pptx. Changes:

1. REPURPOSE slide 26 (Implementation Details — redundant) → "End-to-End Data Flow Story"
2. SIMPLIFY code-heavy slides: 23, 27, 28, 30, 36
3. REORDER all 42 slides for presentation flow
4. UPDATE Outline slide to match new order
5. RENUMBER all slide footers

Does NOT touch: Title, Abstract, Problem, Motivation, Objectives, LitSurvey,
ResearchGaps, ExistingSystems, ProposedSystem, SysArch, TechStack, Dataset,
Methodology, Algorithms, ModelRegistry, ModuleDesign, ExpSetup, Results,
Performance, Validation, APISamples, Dashboard, Advantages, Limitations,
Future, Conclusion, References, ThankYou — those retain their content as-is.
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
import copy

# ── Colours ──────────────────────────────────────────────────────────────────
CRIMSON      = RGBColor(0xB8, 0x11, 0x4F)
DARK_CRIMSON = RGBColor(0xA4, 0x12, 0x3F)
WHITE        = RGBColor(0xFF, 0xFF, 0xFF)
DARK_GRAY    = RGBColor(0x33, 0x33, 0x33)
MED_GRAY     = RGBColor(0x66, 0x66, 0x66)
LIGHT_GRAY   = RGBColor(0xF2, 0xF2, 0xF2)
ACCENT_BLUE  = RGBColor(0x44, 0x72, 0xC4)
TEAL         = RGBColor(0x0D, 0x94, 0x88)
NAVY         = RGBColor(0x0A, 0x11, 0x28)
BERRY        = RGBColor(0x6D, 0x2E, 0x46)
ORANGE       = RGBColor(0xED, 0x7D, 0x31)
GREEN        = RGBColor(0x37, 0x86, 0x40)
PURPLE       = RGBColor(0x5A, 0x3E, 0x8A)

FONT_TITLE = "Georgia"
FONT_BODY  = "Times New Roman"

SRC = r"D:\M.TECH\SEM-2\BD\Project\docs\Project_Final_Presentation_v2.pptx"
OUT = r"D:\M.TECH\SEM-2\BD\Project\docs\Project_Final_Presentation_improved.pptx"
prs = Presentation(SRC)


# ── Reusable helpers ─────────────────────────────────────────────────────────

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


def add_text(slide, text, left, top, width, height,
             size=13, color=None, bold=False, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = text
    r.font.name = FONT_BODY; r.font.size = Pt(size)
    r.font.bold = bold; r.font.color.rgb = color or DARK_GRAY
    return tb


def add_box(slide, label, left, top, width, height, fill_color, font_size=11):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                                   left, top, width, height)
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


# ══════════════════════════════════════════════════════════════════════════════
# CHANGE 1: REPURPOSE SLIDE 26 → "End-to-End Data Flow Story"
# (Was "Implementation Details" — redundant paragraph repeating other slides)
# ══════════════════════════════════════════════════════════════════════════════
print("1. Rebuilding Slide 26 -> End-to-End Data Flow Story...")
slide_story = prs.slides[25]  # 0-indexed
clear_slide(slide_story)

add_title(slide_story, "End-to-End Data Flow Story")
add_text(slide_story,
    "How data travels from public APIs to the browser dashboard in real-time:",
    Inches(0.5), Inches(1.05), Inches(12.0), Inches(0.35), size=15, color=DARK_GRAY)

# ── Row 1: Steps 1-4 (left to right) ──
row1_y = Inches(1.55)
step_w = Inches(2.65)
step_h = Inches(1.05)
gap = Inches(0.5)

# Step 1: Fetch Live APIs
add_box(slide_story, "Step 1\nFetch Live APIs",
        Inches(0.25), row1_y, step_w, step_h, TEAL, 12)
add_text(slide_story,
    "Satellites from CelesTrak\nAircraft from OpenSky\nWeather from Open-Meteo",
    Inches(0.35), row1_y + step_h + Inches(0.05), step_w, Inches(0.6),
    size=10, color=MED_GRAY, align=PP_ALIGN.CENTER)

add_arrow_right(slide_story, Inches(0.25) + step_w, row1_y + Inches(0.35),
                Inches(0.4), Inches(0.22))

# Step 2: Standardize Data
x2 = Inches(0.25) + step_w + gap + Inches(0.15)
add_box(slide_story, "Step 2\nStandardize Data",
        x2, row1_y, step_w, step_h, ACCENT_BLUE, 12)
add_text(slide_story,
    "All sources converted into\none common TelemetryEnvelope",
    x2 + Inches(0.1), row1_y + step_h + Inches(0.05), step_w, Inches(0.6),
    size=10, color=MED_GRAY, align=PP_ALIGN.CENTER)

add_arrow_right(slide_story, x2 + step_w, row1_y + Inches(0.35),
                Inches(0.4), Inches(0.22))

# Step 3: Stream via Kafka
x3 = x2 + step_w + gap + Inches(0.15)
add_box(slide_story, "Step 3\nStream via Kafka",
        x3, row1_y, step_w, step_h, NAVY, 12)
add_text(slide_story,
    "Decoupling + Scalability\n+ Replay capability",
    x3 + Inches(0.1), row1_y + step_h + Inches(0.05), step_w, Inches(0.6),
    size=10, color=MED_GRAY, align=PP_ALIGN.CENTER)

add_arrow_right(slide_story, x3 + step_w, row1_y + Inches(0.35),
                Inches(0.4), Inches(0.22))

# Step 4: Backend Processing
x4 = x3 + step_w + gap + Inches(0.15)
add_box(slide_story, "Step 4\nBackend Processing",
        x4, row1_y, step_w, step_h, CRIMSON, 12)
add_text(slide_story,
    "Consume Kafka, update cache,\npersist PostGIS, push via WS",
    x4 + Inches(0.1), row1_y + step_h + Inches(0.05), step_w, Inches(0.6),
    size=10, color=MED_GRAY, align=PP_ALIGN.CENTER)

# ── Connector from Row 1 to Row 2 ──
add_arrow_down(slide_story, x4 + Inches(1.2), row1_y + step_h + Inches(0.65),
               Inches(0.28), Inches(0.35))

# ── Row 2: Steps 5-7 (right to left, snake pattern) ──
row2_y = Inches(3.75)

# Step 5: Store in PostGIS (right side)
add_box(slide_story, "Step 5\nStore in PostGIS",
        x4, row2_y, step_w, step_h, BERRY, 12)
add_text(slide_story,
    "Geospatial queries, spatial\nindexing, historical storage",
    x4 + Inches(0.1), row2_y + step_h + Inches(0.05), step_w, Inches(0.6),
    size=10, color=MED_GRAY, align=PP_ALIGN.CENTER)

# Reverse arrow (pointing left)
s = slide_story.shapes.add_shape(MSO_SHAPE.LEFT_ARROW,
    x3 + step_w, row2_y + Inches(0.35), Inches(0.4), Inches(0.22))
s.fill.solid(); s.fill.fore_color.rgb = DARK_CRIMSON; s.line.fill.background()

# Step 6: ML Prediction Cycle
add_box(slide_story, "Step 6\nML Prediction (20s cycle)",
        x3, row2_y, step_w, step_h, PURPLE, 12)
add_text(slide_story,
    "Forecasting, anomaly detection,\ndensity, conjunction screening",
    x3 + Inches(0.1), row2_y + step_h + Inches(0.05), step_w, Inches(0.6),
    size=10, color=MED_GRAY, align=PP_ALIGN.CENTER)

s = slide_story.shapes.add_shape(MSO_SHAPE.LEFT_ARROW,
    x2 + step_w, row2_y + Inches(0.35), Inches(0.4), Inches(0.22))
s.fill.solid(); s.fill.fore_color.rgb = DARK_CRIMSON; s.line.fill.background()

# Step 7: Frontend Visualization
add_box(slide_story, "Step 7\nFrontend Dashboard",
        x2, row2_y, step_w, step_h, GREEN, 12)
add_text(slide_story,
    "WebSocket live updates\nCesiumJS 3D, MapLibre 2D\nAnalytics dashboard",
    x2 + Inches(0.1), row2_y + step_h + Inches(0.05), step_w, Inches(0.6),
    size=10, color=MED_GRAY, align=PP_ALIGN.CENTER)

# ── Why boxes (bottom) ──
why_y = Inches(5.6)
why_h = Inches(0.65)

add_box(slide_story, "Why Kafka?\nDecouples producers from consumers.\nServices scale independently.\nReplay on restart.",
        Inches(0.3), why_y, Inches(3.9), why_h, NAVY, 9)

add_box(slide_story, "Why PostGIS?\nNative spatial queries (ST_DWithin).\nGiST indexes for fast lookups.\nHistorical trajectory storage.",
        Inches(4.4), why_y, Inches(3.9), why_h, BERRY, 9)

add_box(slide_story, "Why TelemetryEnvelope?\nOne schema for all 3 domains.\nBackend processes all alike.\nSimplifies Kafka routing.",
        Inches(8.5), why_y, Inches(3.9), why_h, TEAL, 9)


# ══════════════════════════════════════════════════════════════════════════════
# CHANGE 2: SIMPLIFY SLIDE 23 — ML Inference
# ══════════════════════════════════════════════════════════════════════════════
print("2. Simplifying Slide 23 (ML Inference)...")
slide23 = prs.slides[22]
clear_slide(slide23)

add_title(slide23, "ML Inference — Predictions Every 20 Seconds")

# ── Inference loop ──
add_subtitle(slide23, "The 20-Second Inference Cycle", Inches(1.1))

loop_steps = [
    ("Wait 10s\nat Startup", NAVY),
    ("Read\nLive State", ACCENT_BLUE),
    ("Run Satellite\nPredictor", TEAL),
    ("Run Aircraft\nPredictor", TEAL),
    ("Publish to\nKafka", CRIMSON),
    ("Sleep 20s\nRepeat", BERRY),
]
for i, (label, color) in enumerate(loop_steps):
    x = Inches(0.25 + i * 2.13)
    add_box(slide23, label, x, Inches(1.55), Inches(1.9), Inches(0.75), color, 11)
    if i < len(loop_steps) - 1:
        add_arrow_right(slide23, x + Inches(1.9), Inches(1.82), Inches(0.2), Inches(0.2))

add_text(slide23,
    "CPU-bound inference runs in a thread-pool executor so it never blocks the Kafka consumer.",
    Inches(0.5), Inches(2.5), Inches(12.2), Inches(0.35), size=12, color=MED_GRAY)

# ── Satellite predictor ──
add_subtitle(slide23, "SatellitePredictor — 4 Tasks Per Cycle", Inches(3.0))

sat_tasks = [
    ("Trajectory\nForecast\n(SGP4 orbit\nphysics)", TEAL),
    ("Conjunction\nRisk\n(pair-wise\nproximity)", CRIMSON),
    ("Density Grid\n(288-cell\n15-degree map)", ACCENT_BLUE),
    ("Anomaly\nDetection\n(z-score /\nIsol. Forest)", BERRY),
]
for i, (label, color) in enumerate(sat_tasks):
    x = Inches(0.4 + i * 3.1)
    add_box(slide23, label, x, Inches(3.45), Inches(2.6), Inches(0.95), color, 11)
    if i < len(sat_tasks) - 1:
        add_arrow_right(slide23, x + Inches(2.6), Inches(3.85), Inches(0.45), Inches(0.22))

# ── Aircraft predictor ──
add_subtitle(slide23, "AircraftPredictor — 3 Tasks Per Cycle", Inches(4.6))

air_tasks = [
    ("Trajectory\nForecast\n(Dead-Reckoning)", TEAL),
    ("Density Grid\n(288-cell\n15-degree map)", ACCENT_BLUE),
    ("Anomaly\nDetection\n(Robust z-score)", BERRY),
]
for i, (label, color) in enumerate(air_tasks):
    x = Inches(0.8 + i * 4.0)
    add_box(slide23, label, x, Inches(5.05), Inches(3.3), Inches(0.85), color, 11)
    if i < len(air_tasks) - 1:
        add_arrow_right(slide23, x + Inches(3.3), Inches(5.35), Inches(0.55), Inches(0.22))

add_text(slide23,
    "Skips aircraft on ground, stationary, or stale (>180s). Minimum 8 airborne needed for anomaly scoring.",
    Inches(0.5), Inches(6.1), Inches(12.2), Inches(0.35), size=12, color=MED_GRAY)


# ══════════════════════════════════════════════════════════════════════════════
# CHANGE 3: SIMPLIFY SLIDE 27 — Ingestion Adapters
# ══════════════════════════════════════════════════════════════════════════════
print("3. Simplifying Slide 27 (Ingestion Adapters)...")
slide27 = prs.slides[26]
clear_slide(slide27)

add_title(slide27, "Data Ingestion — Three Live Sources, Always Running")

# ── Satellite ──
add_subtitle(slide27, "Satellite Adapter  (CelesTrak + SGP4)", Inches(1.1))
sat_steps = [
    ("Fetch TLE\nfrom CelesTrak\nevery 6 hours", TEAL),
    ("SGP4\nPropagation\n(position now)", ACCENT_BLUE),
    ("Convert to\nLon / Lat / Alt", NAVY),
    ("Publish to\nKafka\n100 sats / 10s", CRIMSON),
]
for i, (label, color) in enumerate(sat_steps):
    x = Inches(0.3 + i * 3.15)
    add_box(slide27, label, x, Inches(1.5), Inches(2.65), Inches(0.85), color, 11)
    if i < len(sat_steps) - 1:
        add_arrow_right(slide27, x + Inches(2.65), Inches(1.85), Inches(0.45), Inches(0.22))

# ── Aircraft ──
add_subtitle(slide27, "Aircraft Adapter  (OpenSky + OAuth2)", Inches(2.55))
air_steps = [
    ("Get OAuth2\nBearer Token\n(cached)", TEAL),
    ("Fetch Live\nFlights\n(500-1500)", ACCENT_BLUE),
    ("Rate-limited?\nBackoff\n45s - 600s", ORANGE),
    ("Publish to\nKafka\nevery 60s", CRIMSON),
]
for i, (label, color) in enumerate(air_steps):
    x = Inches(0.3 + i * 3.15)
    add_box(slide27, label, x, Inches(2.95), Inches(2.65), Inches(0.85), color, 11)
    if i < len(air_steps) - 1:
        add_arrow_right(slide27, x + Inches(2.65), Inches(3.3), Inches(0.45), Inches(0.22))

# ── Weather ──
add_subtitle(slide27, "Weather Adapter  (Open-Meteo — No API Key)", Inches(4.0))
wea_steps = [
    ("6 Global\nCity Stations\n(London, NY...)", GREEN),
    ("Fetch Temp,\nWind, Rain,\nPressure", TEAL),
    ("Convert to\nTelemetry\nEnvelope", NAVY),
    ("Publish to\nKafka\nevery 5 min", CRIMSON),
]
for i, (label, color) in enumerate(wea_steps):
    x = Inches(0.3 + i * 3.15)
    add_box(slide27, label, x, Inches(4.4), Inches(2.65), Inches(0.85), color, 11)
    if i < len(wea_steps) - 1:
        add_arrow_right(slide27, x + Inches(2.65), Inches(4.75), Inches(0.45), Inches(0.22))

add_text(slide27,
    "All three adapters are independent async processes. If OpenSky blocks (HTTP 429), "
    "aircraft backs off automatically — satellite and weather continue unaffected.",
    Inches(0.5), Inches(5.5), Inches(12.2), Inches(0.5), size=12, color=MED_GRAY)


# ══════════════════════════════════════════════════════════════════════════════
# CHANGE 4: SIMPLIFY SLIDE 28 — Spark Analytics
# ══════════════════════════════════════════════════════════════════════════════
print("4. Simplifying Slide 28 (Spark Analytics)...")
slide28 = prs.slides[27]
clear_slide(slide28)

add_title(slide28, "Spark Analytics — 4 Streaming Jobs in Parallel")

add_text(slide28,
    "PySpark Structured Streaming reads from Kafka every 30 seconds, processes telemetry, "
    "and writes results to the analytics schema in PostGIS.",
    Inches(0.5), Inches(1.1), Inches(12.2), Inches(0.4), size=14, color=DARK_GRAY)

jobs = [
    ("Stream Aggregates", ACCENT_BLUE, [
        "Input: All 3 Kafka telemetry topics",
        "Groups data into 60-second windows",
        "Calculates: count, avg altitude, avg speed",
        "Output: analytics.stream_aggregates",
    ]),
    ("Congestion Hotspots", TEAL, [
        "Input: Aircraft + satellite positions",
        "KMeans clustering (k=6 aircraft, k=5 sat)",
        "Identifies top geographic density zones",
        "Output: analytics.congestion_hotspots",
    ]),
    ("Anomaly Scoring", BERRY, [
        "Input: Aircraft telemetry micro-batches",
        "Robust z-score (median + MAD method)",
        "Flags unusual altitude / speed / climb",
        "Output: analytics.anomaly_scores",
    ]),
    ("Risk Prediction", CRIMSON, [
        "Input: Telemetry binned into 15-deg grid",
        "XGBoost / GBT predicts 15-min risk",
        "Features: density, mean alt, alt spread",
        "Output: analytics.risk_predictions",
    ]),
]

card_pos = [
    (Inches(0.3), Inches(1.75)),
    (Inches(6.4), Inches(1.75)),
    (Inches(0.3), Inches(4.0)),
    (Inches(6.4), Inches(4.0)),
]

for (label, color, bullets), (cx, cy) in zip(jobs, card_pos):
    add_box(slide28, label, cx, cy, Inches(5.8), Inches(0.42), color, 13)
    tb = slide28.shapes.add_textbox(cx, cy + Inches(0.45), Inches(5.8), Inches(1.7))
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

add_text(slide28,
    "All jobs:  30-second trigger  |  Fault-tolerant (exceptions logged, stream never crashes)  |  Health tracked in spark_job_runs table",
    Inches(0.5), Inches(6.1), Inches(12.2), Inches(0.35), size=12,
    bold=False, color=DARK_CRIMSON, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════════════════════
# CHANGE 5: SIMPLIFY SLIDE 30 — Docker Infrastructure
# ══════════════════════════════════════════════════════════════════════════════
print("5. Simplifying Slide 30 (Docker Infrastructure)...")
slide30 = prs.slides[29]
clear_slide(slide30)

add_title(slide30, "Docker Stack — 7 Services, One Command")

add_text(slide30,
    "The full platform starts with docker compose up and reaches healthy in under 60 seconds.",
    Inches(0.5), Inches(1.1), Inches(12.2), Inches(0.35), size=14, color=DARK_GRAY)

# Layer 1: Foundation
add_subtitle(slide30, "Foundation Layer  (starts first)", Inches(1.6))
foundation = [
    ("geo-postgres\nPostgreSQL 16\n+ PostGIS 3.4", NAVY),
    ("geo-zookeeper\nApache\nZooKeeper", RGBColor(0x55, 0x44, 0x00)),
    ("geo-kafka\nApache Kafka 7.7\nMessage Bus", RGBColor(0x22, 0x55, 0x22)),
]
for i, (label, color) in enumerate(foundation):
    x = Inches(0.4 + i * 4.2)
    add_box(slide30, label, x, Inches(2.0), Inches(3.6), Inches(0.85), color, 10)
    if i < len(foundation) - 1:
        add_arrow_right(slide30, x + Inches(3.6), Inches(2.35), Inches(0.55), Inches(0.22))

# Layer 2: Application
add_subtitle(slide30, "Application Layer  (starts after Kafka is ready)", Inches(3.05))
apps = [
    ("geo-backend\nFastAPI + WS\n:8000", CRIMSON),
    ("geo-ingestion\nLive data from\n3 APIs", TEAL),
    ("geo-ml\nPredictions\nevery 20s", BERRY),
    ("geo-spark\n4 streaming\njobs", ACCENT_BLUE),
]
for i, (label, color) in enumerate(apps):
    x = Inches(0.3 + i * 3.1)
    add_box(slide30, label, x, Inches(3.45), Inches(2.65), Inches(0.8), color, 10)

# Layer 3: Frontend
add_text(slide30,
    "geo-frontend  (Nginx + React build, port 3000, reverse-proxies API to geo-backend)",
    Inches(0.5), Inches(4.45), Inches(12.2), Inches(0.3), size=12, color=DARK_GRAY)

# Key facts
facts = [
    ("7 Containers\nOne compose\nfile", NAVY),
    ("4 Shared\nVolumes\n(DB, ML, Spark)", TEAL),
    ("geo_net\nBridge\nNetwork", ACCENT_BLUE),
    ("~60 Seconds\nto All\nHealthy", GREEN),
    ("Auto Restart\nML + Ingestion\non crash", CRIMSON),
]
for i, (label, color) in enumerate(facts):
    x = Inches(0.3 + i * 2.42)
    add_box(slide30, label, x, Inches(4.95), Inches(2.1), Inches(0.85), color, 10)


# ══════════════════════════════════════════════════════════════════════════════
# CHANGE 6: SIMPLIFY SLIDE 36 — Frontend Rendering Pipeline
# Remove overlap with WebSocket slide (15). Focus on per-mode strategy only.
# ══════════════════════════════════════════════════════════════════════════════
print("6. Simplifying Slide 36 (Frontend Rendering Pipeline)...")
slide36 = prs.slides[35]
clear_slide(slide36)

add_title(slide36, "Frontend Rendering — Per-Mode Strategy")

add_text(slide36,
    "Each visualization mode uses its own rendering engine and data strategy, "
    "but all share the same WebSocket live-data pipeline (see WebSocket slide).",
    Inches(0.5), Inches(1.05), Inches(12.2), Inches(0.35), size=14, color=DARK_GRAY)

# 4 mode cards
modes = [
    ("Space Mode", "CesiumJS 3D Globe", NAVY, [
        "Satellite orbits as Cesium Entities",
        "288-cell density grid (RectangleGraphics)",
        "Forecast trajectories (PolylineGraphics)",
        "Anomaly halos + AI Risk Panel",
    ]),
    ("Air Mode", "MapLibre GL 2D Map", ACCENT_BLUE, [
        "1,500+ aircraft as raster icons",
        "Imperative setData() at 20-24 fps",
        "Dark basemap, altitude-band coloring",
        "Congestion heatmap overlay",
    ]),
    ("Weather Mode", "MapLibre GL 2D", TEAL, [
        "RainViewer radar tiles (8 frames)",
        "Temperature heatmap layer",
        "280-particle animated wind field",
        "Infrared cloud overlay",
    ]),
    ("Analytics Mode", "Recharts + Heatmap", BERRY, [
        "14-panel AI Operations Center",
        "Model status + severity-ranked alerts",
        "Horizon toggle (30/60/90 min)",
        "Timeline replay + sparklines",
    ]),
]

for i, (title, engine, color, bullets) in enumerate(modes):
    cx = Inches(0.3) if i % 2 == 0 else Inches(6.4)
    cy = Inches(1.6) if i < 2 else Inches(3.8)
    # Header
    add_box(slide36, f"{title}  ({engine})", cx, cy, Inches(5.8), Inches(0.42), color, 12)
    # Bullets
    tb = slide36.shapes.add_textbox(cx, cy + Inches(0.45), Inches(5.8), Inches(1.6))
    tf = tb.text_frame; tf.word_wrap = True
    for j, bullet in enumerate(bullets):
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        p.space_after = Pt(2)
        pPr = p._p.get_or_add_pPr()
        for ch in list(pPr):
            if 'buNone' in ch.tag or 'buChar' in ch.tag:
                pPr.remove(ch)
        pPr.append(pPr.makeelement(qn('a:buChar'), {'char': '•'}))
        r = p.add_run(); r.text = bullet
        r.font.name = FONT_BODY; r.font.size = Pt(12)
        r.font.color.rgb = DARK_GRAY

# Performance rules (concise)
add_text(slide36,
    "Key Rules:  100ms WS coalescing  |  Imperative rAF rendering (bypasses React)  |  Single viewport (one WebGL context at a time)  |  Stale tracks pinned after 180s",
    Inches(0.3), Inches(6.0), Inches(12.5), Inches(0.35), size=11,
    bold=True, color=DARK_CRIMSON, align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════════════════════════════
# CHANGE 7: UPDATE OUTLINE SLIDE (index 1) to reflect new flow
# ══════════════════════════════════════════════════════════════════════════════
print("7. Updating Outline slide...")
slide_outline = prs.slides[1]
# Find and replace the outline text box (second textbox, after title)
for shape in slide_outline.shapes:
    if hasattr(shape, 'text') and shape.text_frame:
        txt = shape.text.strip()
        if txt.startswith("Introduction") or txt.startswith("Outline") and len(txt) < 10:
            continue  # skip title
        if "Introduction" in txt and "Problem" in txt:
            # This is the outline content box — rebuild its text
            tf = shape.text_frame
            # Clear existing paragraphs
            for p in list(tf.paragraphs):
                p.clear()
            # Remove all paragraphs except first
            while len(tf.paragraphs) > 1:
                tf._txBody.remove(tf.paragraphs[-1]._p)

            outline_items = [
                "Introduction & Motivation",
                "Problem Statement & Research Gaps",
                "Literature Survey",
                "Proposed System & Architecture",
                "End-to-End Data Flow Story",
                "Kafka Streaming Pipeline",
                "Technology Stack & Dataset",
                "Methodology (5 Phases)",
                "Data Ingestion Layer",
                "Backend Processing & REST API",
                "Database Schema (PostGIS)",
                "ML Prediction Engine & Model Registry",
                "Spark Analytics Layer",
                "Dashboard Visualization & Frontend",
                "Docker Infrastructure",
                "Results, Performance & Validation",
                "Conclusion & Future Work",
            ]
            for i, item in enumerate(outline_items):
                if i == 0:
                    p = tf.paragraphs[0]
                else:
                    p = tf.add_paragraph()
                p.space_after = Pt(4)
                r = p.add_run()
                r.text = item
                r.font.name = FONT_BODY
                r.font.size = Pt(16)
                r.font.color.rgb = DARK_GRAY
            break


# ══════════════════════════════════════════════════════════════════════════════
# CHANGE 8: REORDER SLIDES for storytelling flow
# ══════════════════════════════════════════════════════════════════════════════
print("8. Reordering all 42 slides for presentation flow...")

# Current 0-indexed slide positions → desired order
desired = [
    0,   # 1.  Title
    1,   # 2.  Outline (updated)
    2,   # 3.  Abstract
    3,   # 4.  Problem Statement
    4,   # 5.  Motivation
    5,   # 6.  Objectives
    6,   # 7.  Literature Survey
    7,   # 8.  Literature Survey (Continued)
    8,   # 9.  Research Gaps
    9,   # 10. Existing Systems
    10,  # 11. Proposed System
    11,  # 12. System Architecture
    25,  # 13. End-to-End Data Flow Story  (was slide 26, repurposed)
    15,  # 14. Data Flow — Three Pipelines (simplified earlier)
    16,  # 15. Kafka Pipeline (simplified earlier)
    17,  # 16. Technology Stack
    18,  # 17. Dataset Description
    20,  # 18. Methodology
    26,  # 19. Ingestion Adapters (simplified)
    12,  # 20. Backend Internals (simplified earlier)
    13,  # 21. REST API Endpoints
    14,  # 22. WebSocket Channels (simplified earlier)
    19,  # 23. PostGIS Database Schema
    21,  # 24. Algorithms & ML Models
    22,  # 25. ML Inference (simplified)
    23,  # 26. Model Registry
    27,  # 27. Spark Analytics (simplified)
    24,  # 28. Module-wise Design
    34,  # 29. Dashboard Visualization
    35,  # 30. Frontend Rendering (simplified)
    29,  # 31. Docker Infrastructure (simplified)
    28,  # 32. Experimental Setup
    30,  # 33. Results & Analysis
    31,  # 34. Performance Metrics
    32,  # 35. Live Validation Evidence
    33,  # 36. API Response Samples
    36,  # 37. Advantages
    37,  # 38. Limitations
    38,  # 39. Future Enhancements
    39,  # 40. Conclusion
    40,  # 41. References
    41,  # 42. Thank You
]

assert len(desired) == 42, f"Expected 42, got {len(desired)}"
assert set(desired) == set(range(42)), f"Missing or duplicate indices: {set(range(42)) - set(desired)}"

# Reorder via XML
sldIdLst = prs.element.find(qn('p:sldIdLst'))
sldIds = list(sldIdLst)
reordered = [sldIds[i] for i in desired]
for child in list(sldIdLst):
    sldIdLst.remove(child)
for elem in reordered:
    sldIdLst.append(elem)


# ══════════════════════════════════════════════════════════════════════════════
# CHANGE 9: RENUMBER all slide footers
# ══════════════════════════════════════════════════════════════════════════════
print("9. Renumbering all slide footers...")
for i, slide in enumerate(prs.slides):
    slide_num = i + 1
    for shape in slide.shapes:
        if hasattr(shape, 'text') and shape.text_frame:
            if shape.left < 150000 and shape.top > 5900000:
                for para in shape.text_frame.paragraphs:
                    for run in para.runs:
                        t = run.text.strip()
                        if t.isdigit() or t == "":
                            run.text = str(slide_num)


# ── Save ─────────────────────────────────────────────────────────────────────
prs.save(OUT)
print(f"\nDone! Saved to: {OUT}")
print(f"Total slides: {len(prs.slides)}")
print()

# Print final order for verification
for i, slide in enumerate(prs.slides):
    title = ""
    for shape in slide.shapes:
        if hasattr(shape, 'text') and shape.text.strip():
            t = shape.text.strip()[:70].replace('\n', ' | ')
            title = t
            break
    print(f"  {i+1:2d}. {title}")
