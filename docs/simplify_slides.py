"""
Simplify slides 13, 15, 16, 17 — remove code-heavy content,
replace with clean visual flows a presenter can explain easily.
ONLY touches these 4 slides. Everything else untouched.
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

CRIMSON = RGBColor(0xB8, 0x11, 0x4F)
DARK_CRIMSON = RGBColor(0xA4, 0x12, 0x3F)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK_GRAY = RGBColor(0x33, 0x33, 0x33)
MED_GRAY = RGBColor(0x66, 0x66, 0x66)
ACCENT_BLUE = RGBColor(0x44, 0x72, 0xC4)
TEAL = RGBColor(0x0D, 0x94, 0x88)
NAVY = RGBColor(0x0A, 0x11, 0x28)
BERRY = RGBColor(0x6D, 0x2E, 0x46)
ORANGE = RGBColor(0xED, 0x7D, 0x31)

FONT_TITLE = "Georgia"
FONT_BODY = "Times New Roman"

PPT = r"D:\M.TECH\SEM-2\BD\Project\docs\Project_Final_Presentation.pptx"
prs = Presentation(PPT)


def clear_slide(slide, keep_footer=True):
    """Remove all shapes except footer bar, footer text, and slide number."""
    sp_tree = slide.shapes._spTree
    to_remove = []
    for shape in slide.shapes:
        if keep_footer:
            # Keep footer rectangle (bottom bar), footer text, slide number
            if shape.top >= Emu(6300000):  # anything in bottom ~0.6 inch
                continue
        to_remove.append(shape._element)
    for elem in to_remove:
        sp_tree.remove(elem)


def add_title(slide, text):
    txBox = slide.shapes.add_textbox(Inches(0.5), Inches(0.46), Inches(12.0), Inches(0.56))
    tf = txBox.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; run = p.add_run()
    run.text = text; run.font.name = FONT_TITLE
    run.font.size = Pt(30); run.font.bold = True; run.font.color.rgb = DARK_CRIMSON


def add_subtitle(slide, text, top):
    txBox = slide.shapes.add_textbox(Inches(0.5), top, Inches(12.0), Inches(0.35))
    tf = txBox.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; run = p.add_run()
    run.text = text; run.font.name = FONT_TITLE
    run.font.size = Pt(18); run.font.bold = True; run.font.color.rgb = DARK_CRIMSON


def add_text(slide, text, left, top, width, height, size=14, color=None, bold=False, align=PP_ALIGN.LEFT):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = align
    run = p.add_run(); run.text = text
    run.font.name = FONT_BODY; run.font.size = Pt(size)
    run.font.bold = bold; run.font.color.rgb = color or DARK_GRAY
    return txBox


def add_box(slide, label, left, top, width, height, fill_color, font_size=11):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid(); shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    tf = shape.text_frame; tf.word_wrap = True
    tf.margin_left = Pt(4); tf.margin_right = Pt(4)
    tf.margin_top = Pt(2); tf.margin_bottom = Pt(2)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    run = p.add_run(); run.text = label
    run.font.name = FONT_BODY; run.font.size = Pt(font_size)
    run.font.bold = True; run.font.color.rgb = WHITE
    return shape


def add_arrow_right(slide, left, top, width=Inches(0.25), height=Inches(0.25)):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, left, top, width, height)
    shape.fill.solid(); shape.fill.fore_color.rgb = DARK_CRIMSON
    shape.line.fill.background()


def add_arrow_down(slide, left, top, width=Inches(0.3), height=Inches(0.3)):
    shape = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, left, top, width, height)
    shape.fill.solid(); shape.fill.fore_color.rgb = DARK_CRIMSON
    shape.line.fill.background()


def add_bullets(slide, items, left, top, width, height, size=14, spacing=Pt(5)):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame; tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = spacing
        pPr = p._p.get_or_add_pPr()
        for ch in list(pPr):
            if 'buNone' in ch.tag or 'buChar' in ch.tag: pPr.remove(ch)
        pPr.append(pPr.makeelement(qn('a:buChar'), {'char': '•'}))
        if isinstance(item, tuple):
            r1 = p.add_run(); r1.text = item[0]
            r1.font.name = FONT_BODY; r1.font.size = Pt(size)
            r1.font.bold = True; r1.font.color.rgb = DARK_GRAY
            r2 = p.add_run(); r2.text = item[1]
            r2.font.name = FONT_BODY; r2.font.size = Pt(size)
            r2.font.color.rgb = DARK_GRAY
        else:
            run = p.add_run(); run.text = item
            run.font.name = FONT_BODY; run.font.size = Pt(size)
            run.font.color.rgb = DARK_GRAY


# ════════════════════════════════════════════════════════════
# SLIDE 13 — Backend Internal Architecture
# Simplify: show WHAT HAPPENS when server starts + request flow
# ════════════════════════════════════════════════════════════
print("Rebuilding Slide 13...")
slide13 = prs.slides[12]
clear_slide(slide13)

add_title(slide13, "How the Backend Works Internally")

# Section 1: Startup flow as a visual pipeline
add_subtitle(slide13, "What happens when the server starts?", Inches(1.15))

startup_steps = [
    ("Create\nDB Tables", ACCENT_BLUE),
    ("Load Last 2h\nfrom PostGIS", TEAL),
    ("Start Write\nQueue", BERRY),
    ("Connect to\nKafka", NAVY),
    ("Start Message\nRouter", CRIMSON),
]
for i, (label, color) in enumerate(startup_steps):
    x = Inches(0.3 + i * 2.5)
    add_box(slide13, label, x, Inches(1.6), Inches(2.1), Inches(0.75), color, font_size=12)
    if i < len(startup_steps) - 1:
        add_arrow_right(slide13, x + Inches(2.1), Inches(1.75))

add_text(slide13,
    "The backend primes its in-memory cache from PostGIS on startup (last 2 hours) so the dashboard shows data immediately, even if ingestion hasn't started yet.",
    Inches(0.5), Inches(2.55), Inches(12.0), Inches(0.5), size=13, color=MED_GRAY)

# Section 2: What happens when a Kafka message arrives
add_subtitle(slide13, "What happens when a message arrives from Kafka?", Inches(3.2))

# Flow: Message -> Check Type -> Route
add_box(slide13, "Kafka\nMessage", Inches(0.3), Inches(3.7), Inches(1.5), Inches(0.7), NAVY, 12)
add_arrow_right(slide13, Inches(1.8), Inches(3.85))
add_box(slide13, "Is it a\nPrediction?", Inches(2.2), Inches(3.7), Inches(1.7), Inches(0.7), CRIMSON, 12)

# YES branch
add_text(slide13, "YES", Inches(4.0), Inches(3.55), Inches(0.5), Inches(0.3), size=11, bold=True, color=CRIMSON)
add_arrow_right(slide13, Inches(3.9), Inches(3.85))
add_box(slide13, "Save to\nPrediction Cache", Inches(4.3), Inches(3.7), Inches(1.8), Inches(0.7), BERRY, 11)
add_arrow_right(slide13, Inches(6.1), Inches(3.85))
add_box(slide13, "Broadcast to\n'predictions' WS", Inches(6.5), Inches(3.7), Inches(1.8), Inches(0.7), TEAL, 11)

# NO branch
add_text(slide13, "NO (Telemetry)", Inches(2.3), Inches(4.55), Inches(1.8), Inches(0.3), size=11, bold=True, color=ACCENT_BLUE)
add_arrow_down(slide13, Inches(2.9), Inches(4.4))

add_box(slide13, "Update\nSnapshot Store", Inches(0.3), Inches(4.9), Inches(1.7), Inches(0.7), ACCENT_BLUE, 11)
add_arrow_right(slide13, Inches(2.0), Inches(5.05))
add_box(slide13, "Queue for\nPostGIS Write", Inches(2.4), Inches(4.9), Inches(1.7), Inches(0.7), TEAL, 11)
add_arrow_right(slide13, Inches(4.1), Inches(5.05))
add_box(slide13, "Broadcast to\nDomain WS Channel", Inches(4.5), Inches(4.9), Inches(2.0), Inches(0.7), NAVY, 11)

# Key facts box
add_text(slide13,
    "Writes are batched (200 events or every 2 seconds) for efficiency. The snapshot store is an in-memory cache that powers the /latest API endpoints.",
    Inches(0.5), Inches(5.85), Inches(8.0), Inches(0.5), size=13, color=MED_GRAY)

# Screenshot note
add_box(slide13, "Run: curl http://localhost:8000/api/v1/health\nto see all 6 backend components", Inches(8.8), Inches(5.65), Inches(3.5), Inches(0.7), RGBColor(0x55, 0x55, 0x55), 10)


# ════════════════════════════════════════════════════════════
# SLIDE 15 — WebSocket Channels
# Simplify: show the real-time data delivery pattern visually
# ════════════════════════════════════════════════════════════
print("Rebuilding Slide 15...")
slide15 = prs.slides[14]
clear_slide(slide15)

add_title(slide15, "Real-Time Data Delivery via WebSocket")

add_text(slide15, "The browser connects to the backend via WebSocket to receive live updates without polling.",
         Inches(0.5), Inches(1.15), Inches(12.0), Inches(0.35), size=15, color=DARK_GRAY)

# 4 channel boxes with descriptions
channels = [
    ("satellite", "~10 updates/sec\n126 satellites", TEAL),
    ("aircraft", "~1500 every 60s\nburst delivery", ACCENT_BLUE),
    ("weather", "~6 every 5 min\n6 stations", RGBColor(0x70, 0xAD, 0x47)),
    ("predictions", "~1 every 20s\nML results", BERRY),
]

for i, (name, desc, color) in enumerate(channels):
    x = Inches(0.3 + i * 3.1)
    add_box(slide15, f"ws://localhost:8000\n/api/v1/ws/{name}", x, Inches(1.7), Inches(2.7), Inches(0.7), color, 11)
    add_text(slide15, desc, x + Inches(0.2), Inches(2.5), Inches(2.4), Inches(0.6), size=12, color=MED_GRAY, align=PP_ALIGN.CENTER)

# How the frontend uses it
add_subtitle(slide15, "How the Frontend Handles WebSocket Data", Inches(3.4))

# Visual flow
ws_steps = [
    ("WebSocket\nFrame Arrives", NAVY),
    ("Store in\nEntity Map", ACCENT_BLUE),
    ("Wait 100ms\n(Batch Updates)", TEAL),
    ("Update React\nState Once", BERRY),
    ("Render Map\nat 20-24 fps", CRIMSON),
]
for i, (label, color) in enumerate(ws_steps):
    x = Inches(0.2 + i * 2.5)
    add_box(slide15, label, x, Inches(3.9), Inches(2.1), Inches(0.7), color, 11)
    if i < len(ws_steps) - 1:
        add_arrow_right(slide15, x + Inches(2.1), Inches(4.05))

add_bullets(slide15, [
    ("Why 100ms throttle? ", "Without it, 1500 aircraft messages would cause 1500 React re-renders. Batching into one update prevents UI freezing."),
    ("Why imperative rendering? ", "The map (MapLibre/CesiumJS) is updated directly via source.setData() in a requestAnimationFrame loop, bypassing React for 20-24 fps performance."),
    ("Cap enforcement: ", "Satellite: 4000 max, Aircraft: 8000 max. Oldest entries are dropped when the cap is reached."),
], Inches(0.5), Inches(4.9), Inches(12.0), Inches(1.5), size=13, spacing=Pt(4))


# ════════════════════════════════════════════════════════════
# SLIDE 16 — Data Flow Pipeline
# Keep the 3-plane diagram (it's already visual!) but add
# simple explanation text below each plane
# ════════════════════════════════════════════════════════════
print("Rebuilding Slide 16...")
slide16 = prs.slides[15]
clear_slide(slide16)

add_title(slide16, "Data Flow — Three Processing Pipelines")

# ── TELEMETRY PLANE ──
y1 = Inches(1.2)
add_box(slide16, "TELEMETRY\nPIPELINE", Inches(0.3), y1, Inches(1.6), Inches(0.7), CRIMSON, 11)
steps1 = ["APIs\n(CelesTrak,\nOpenSky,\nOpen-Meteo)", "3 Adapters\n(Convert to\nEnvelope)", "Kafka\n(5 Topics)", "Backend\nBridge", "In-Memory\nCache +\nPostGIS", "WebSocket\nto Browser"]
for i, s in enumerate(steps1):
    x = Inches(2.1 + i * 1.75)
    add_box(slide16, s, x, y1, Inches(1.5), Inches(0.95) if '\n' in s and s.count('\n') > 1 else Inches(0.7), ACCENT_BLUE, 9)
    if i < len(steps1) - 1:
        add_arrow_right(slide16, x + Inches(1.5), y1 + Inches(0.2), Inches(0.22), Inches(0.22))

add_text(slide16, "Live data from public APIs flows through Kafka into the database and dashboard in real-time.",
         Inches(2.1), y1 + Inches(1.0), Inches(10.0), Inches(0.3), size=11, color=MED_GRAY)

# ── PREDICTION PLANE ──
y2 = Inches(3.0)
add_box(slide16, "PREDICTION\nPIPELINE", Inches(0.3), y2, Inches(1.6), Inches(0.7), CRIMSON, 11)
steps2 = ["ML Reads\nLatest State\nfrom Cache", "Forecast\nTrajectories\n(SGP4 / DR)", "Predict\nDensity Grid\n(288 cells)", "Detect\nAnomalies\n(z-score/IF)", "Publish to\nKafka +\nPostGIS"]
for i, s in enumerate(steps2):
    x = Inches(2.1 + i * 2.05)
    add_box(slide16, s, x, y2, Inches(1.8), Inches(0.85), BERRY, 9)
    if i < len(steps2) - 1:
        add_arrow_right(slide16, x + Inches(1.8), y2 + Inches(0.25), Inches(0.22), Inches(0.22))

add_text(slide16, "Every 20 seconds, the ML service reads cached telemetry, runs all prediction tasks, and publishes results back through Kafka.",
         Inches(2.1), y2 + Inches(0.95), Inches(10.0), Inches(0.3), size=11, color=MED_GRAY)

# ── FEATURE PLANE ──
y3 = Inches(4.7)
add_box(slide16, "TRAINING\nPIPELINE", Inches(0.3), y3, Inches(1.6), Inches(0.7), CRIMSON, 11)
steps3 = ["Query\nPostGIS\nHistory", "Build Entity\nSequences\n(per satellite)", "Build Density\nTime Series\n(288 grid cells)", "Create\nSliding\nWindows", "Train\nPyTorch\nModels"]
for i, s in enumerate(steps3):
    x = Inches(2.1 + i * 2.05)
    add_box(slide16, s, x, y3, Inches(1.8), Inches(0.85), TEAL, 9)
    if i < len(steps3) - 1:
        add_arrow_right(slide16, x + Inches(1.8), y3 + Inches(0.25), Inches(0.22), Inches(0.22))

add_text(slide16, "Offline training reads accumulated data from PostGIS, builds feature windows, and saves trained model weights to the shared registry.",
         Inches(2.1), y3 + Inches(0.95), Inches(10.0), Inches(0.3), size=11, color=MED_GRAY)

# Key timing note at bottom
add_text(slide16,
    "Key Timing:  ML inference = every 20s  |  Frontend prediction poll = every 15s  |  WebSocket throttle = 100ms  |  DB write batch = every 2s or 200 events",
    Inches(0.5), Inches(6.15), Inches(11.5), Inches(0.3), size=12, bold=True, color=DARK_CRIMSON, align=PP_ALIGN.CENTER)


# ════════════════════════════════════════════════════════════
# SLIDE 17 — Kafka Pipeline Internals
# Simplify: visual showing 5 topics with who writes/reads
# ════════════════════════════════════════════════════════════
print("Rebuilding Slide 17...")
slide17 = prs.slides[16]
clear_slide(slide17)

add_title(slide17, "Kafka Streaming Pipeline — Who Writes, Who Reads")

add_text(slide17, "Apache Kafka acts as the central nervous system. Every piece of data flows through one of 5 topics:",
         Inches(0.5), Inches(1.15), Inches(12.0), Inches(0.35), size=15, color=DARK_GRAY)

# Visual: Producer -> Topic -> Consumer layout
# Row 1: Satellite telemetry
y = Inches(1.75)
topics = [
    ("Satellite\nAdapter", "geo.satellite.telemetry", "Backend + ML Service", "~600 events/min (10s x 100 satellites)", TEAL),
    ("Aircraft\nAdapter", "geo.aircraft.telemetry", "Backend + ML Service", "~1500 events/60s burst (with OAuth2)", ACCENT_BLUE),
    ("Weather\nAdapter", "geo.weather.observations", "Backend only", "~6 events every 5 minutes", RGBColor(0x70, 0xAD, 0x47)),
    ("ML Service\n(Satellite)", "geo.predictions.satellite", "Backend only", "~1 document every 20 seconds", BERRY),
    ("ML Service\n(Aircraft)", "geo.predictions.aircraft", "Backend only", "~1 document every 20 seconds", BERRY),
]

for i, (producer, topic, consumer, rate, color) in enumerate(topics):
    row_y = y + i * Inches(0.85)
    # Producer box
    add_box(slide17, producer, Inches(0.3), row_y, Inches(1.6), Inches(0.6), color, 10)
    # Arrow
    add_arrow_right(slide17, Inches(1.9), row_y + Inches(0.15), Inches(0.25), Inches(0.25))
    # Topic box (center, dark)
    add_box(slide17, topic, Inches(2.3), row_y, Inches(3.0), Inches(0.6), NAVY, 10)
    # Arrow
    add_arrow_right(slide17, Inches(5.3), row_y + Inches(0.15), Inches(0.25), Inches(0.25))
    # Consumer box
    add_box(slide17, consumer, Inches(5.7), row_y, Inches(2.2), Inches(0.6), CRIMSON, 10)
    # Rate text
    add_text(slide17, rate, Inches(8.1), row_y + Inches(0.1), Inches(4.2), Inches(0.4), size=11, color=MED_GRAY)

# Key facts at bottom
add_subtitle(slide17, "How Kafka ensures reliability:", Inches(5.9))
add_bullets(slide17, [
    ("Exactly-once delivery: ", "Producers use enable_idempotence=True with acks='all' so no message is lost or duplicated."),
    ("Auto-recovery: ", "Consumer offset is set to 'earliest' so if a service restarts, it catches up on any missed messages."),
    ("Rate-limit protection: ", "If OpenSky returns HTTP 429, the adapter backs off (45s, 90s, 180s... up to 600s) and Kafka retains all pending data."),
], Inches(0.5), Inches(6.25), Inches(12.0), Inches(0.7), size=12, spacing=Pt(2))


# ── Save ──
OUT = r"D:\M.TECH\SEM-2\BD\Project\docs\Project_Final_Presentation_v2.pptx"
prs.save(OUT)
print(f"\nDone! Saved to {OUT}")
print("Only slides 13, 15, 16, 17 were modified. All other 38 slides untouched.")
