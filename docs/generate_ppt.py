"""
Generate M.Tech Final Defense Presentation
AI-Powered Real-Time Multi-Domain Geospatial Intelligence Platform
Replicating template design: Crimson theme, Georgia/Times New Roman fonts
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import copy
import os

# ── Design Constants (from template analysis) ──
SLIDE_WIDTH = Emu(12192000)   # 13.33"
SLIDE_HEIGHT = Emu(6858000)   # 7.50"
CRIMSON = RGBColor(0xB8, 0x11, 0x4F)
DARK_CRIMSON = RGBColor(0xA4, 0x12, 0x3F)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLACK = RGBColor(0x00, 0x00, 0x00)
DARK_GRAY = RGBColor(0x33, 0x33, 0x33)
MED_GRAY = RGBColor(0x66, 0x66, 0x66)
LIGHT_GRAY = RGBColor(0xE7, 0xE6, 0xE6)
ACCENT_BLUE = RGBColor(0x44, 0x72, 0xC4)
NAVY = RGBColor(0x0A, 0x11, 0x28)
TEAL = RGBColor(0x0D, 0x94, 0x88)

FONT_TITLE = "Georgia"
FONT_BODY = "Times New Roman"

FOOTER_TEXT = "School of Computing, Bengaluru"

# Content area margins
LEFT_MARGIN = Inches(0.5)
TITLE_TOP = Inches(0.46)
TITLE_HEIGHT = Inches(0.56)
CONTENT_TOP = Inches(1.2)
CONTENT_WIDTH = Inches(12.0)
FOOTER_Y = Inches(6.85)

prs = Presentation()
prs.slide_width = SLIDE_WIDTH
prs.slide_height = SLIDE_HEIGHT


def add_footer(slide, slide_num):
    """Add footer bar + slide number matching template style."""
    # Footer line
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(0), Inches(6.95), SLIDE_WIDTH, Inches(0.55)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = CRIMSON
    line.line.fill.background()

    # Footer text
    txBox = slide.shapes.add_textbox(Inches(3.5), Inches(7.0), Inches(6), Inches(0.4))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = FOOTER_TEXT
    run.font.name = FONT_BODY
    run.font.size = Pt(11)
    run.font.color.rgb = WHITE

    # Slide number
    txBox2 = slide.shapes.add_textbox(Inches(0.15), Inches(7.0), Inches(0.8), Inches(0.4))
    tf2 = txBox2.text_frame
    p2 = tf2.paragraphs[0]
    run2 = p2.add_run()
    run2.text = str(slide_num)
    run2.font.name = FONT_BODY
    run2.font.size = Pt(10)
    run2.font.color.rgb = WHITE


def add_title_bar(slide, title_text):
    """Add crimson-colored title text at top (matching template layout)."""
    txBox = slide.shapes.add_textbox(LEFT_MARGIN, TITLE_TOP, CONTENT_WIDTH, TITLE_HEIGHT)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title_text
    run.font.name = FONT_TITLE
    run.font.size = Pt(30)
    run.font.bold = True
    run.font.color.rgb = DARK_CRIMSON
    return txBox


def add_body_text(slide, text, left=None, top=None, width=None, height=None,
                  font_size=18, bold=False, color=None, align=PP_ALIGN.LEFT):
    """Add body text block."""
    l = left if left else LEFT_MARGIN
    t = top if top else CONTENT_TOP
    w = width if width else CONTENT_WIDTH
    h = height if height else Inches(5.2)
    txBox = slide.shapes.add_textbox(l, t, w, h)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_BODY
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color if color else DARK_GRAY
    return txBox


def add_bullets(slide, items, left=None, top=None, width=None, height=None,
                font_size=16, color=None, spacing=Pt(6)):
    """Add bulleted list."""
    l = left if left else Inches(0.7)
    t = top if top else CONTENT_TOP
    w = width if width else Inches(11.5)
    h = height if height else Inches(5.0)
    txBox = slide.shapes.add_textbox(l, t, w, h)
    tf = txBox.text_frame
    tf.word_wrap = True

    for i, item in enumerate(items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.space_after = spacing
        p.level = 0

        # Bullet character
        pPr = p._pPr
        if pPr is None:
            from pptx.oxml.ns import qn
            pPr = p._p.get_or_add_pPr()
        from pptx.oxml.ns import qn
        buChar = pPr.makeelement(qn('a:buChar'), {'char': '•'})
        # Remove existing bullet elements
        for child in list(pPr):
            if 'buNone' in child.tag or 'buChar' in child.tag:
                pPr.remove(child)
        pPr.append(buChar)

        if isinstance(item, tuple):
            # (bold_part, rest)
            run1 = p.add_run()
            run1.text = item[0]
            run1.font.name = FONT_BODY
            run1.font.size = Pt(font_size)
            run1.font.bold = True
            run1.font.color.rgb = color if color else DARK_GRAY
            run2 = p.add_run()
            run2.text = item[1]
            run2.font.name = FONT_BODY
            run2.font.size = Pt(font_size)
            run2.font.color.rgb = color if color else DARK_GRAY
        else:
            run = p.add_run()
            run.text = item
            run.font.name = FONT_BODY
            run.font.size = Pt(font_size)
            run.font.color.rgb = color if color else DARK_GRAY
    return txBox


def add_table(slide, headers, rows, left=None, top=None, width=None,
              col_widths=None, font_size=13):
    """Add a formatted table."""
    l = left if left else Inches(0.5)
    t = top if top else Inches(1.8)
    w = width if width else Inches(12.0)
    n_rows = len(rows) + 1
    n_cols = len(headers)
    row_h = Inches(0.4)
    table_h = Inches(0.4 * n_rows)

    table_shape = slide.shapes.add_table(n_rows, n_cols, l, t, w, table_h)
    table = table_shape.table

    if col_widths:
        for i, cw in enumerate(col_widths):
            table.columns[i].width = cw

    # Header row
    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = CRIMSON
        for paragraph in cell.text_frame.paragraphs:
            paragraph.font.name = FONT_BODY
            paragraph.font.size = Pt(font_size)
            paragraph.font.bold = True
            paragraph.font.color.rgb = WHITE
            paragraph.alignment = PP_ALIGN.CENTER

    # Data rows
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = table.cell(i + 1, j)
            cell.text = str(val)
            if i % 2 == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(0xF5, 0xF0, 0xF0)
            else:
                cell.fill.solid()
                cell.fill.fore_color.rgb = WHITE
            for paragraph in cell.text_frame.paragraphs:
                paragraph.font.name = FONT_BODY
                paragraph.font.size = Pt(font_size)
                paragraph.font.color.rgb = DARK_GRAY

    return table_shape


def add_placeholder_box(slide, label, left, top, width, height):
    """Add a bordered placeholder for diagrams/images."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(0xF8, 0xF4, 0xF5)
    shape.line.color.rgb = CRIMSON
    shape.line.width = Pt(2)

    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = f"[ {label} ]"
    run.font.name = FONT_TITLE
    run.font.size = Pt(16)
    run.font.color.rgb = MED_GRAY
    run.font.italic = True
    tf.paragraphs[0].space_before = Pt(40)
    return shape


def add_shape_diagram_box(slide, label, left, top, width, height, fill_color=None):
    """Add a filled box for architecture diagrams."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color if fill_color else CRIMSON
    shape.line.fill.background()
    tf = shape.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = label
    run.font.name = FONT_BODY
    run.font.size = Pt(11)
    run.font.bold = True
    run.font.color.rgb = WHITE
    return shape


def add_arrow(slide, left, top, width, height):
    """Add a downward arrow."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.DOWN_ARROW, left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = DARK_CRIMSON
    shape.line.fill.background()
    return shape


def add_right_arrow(slide, left, top, width, height):
    """Add a right arrow."""
    shape = slide.shapes.add_shape(
        MSO_SHAPE.RIGHT_ARROW, left, top, width, height
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = DARK_CRIMSON
    shape.line.fill.background()
    return shape


# ════════════════════════════════════════════════════════════
# SLIDE 1: TITLE SLIDE
# ════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
# Full crimson background
bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_WIDTH, SLIDE_HEIGHT)
bg.fill.solid()
bg.fill.fore_color.rgb = CRIMSON
bg.line.fill.background()

# Title band
title_band = slide.shapes.add_shape(
    MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(1.1), Inches(12.3), Inches(1.2)
)
title_band.fill.solid()
title_band.fill.fore_color.rgb = RGBColor(0x8E, 0x0E, 0x3E)
title_band.line.fill.background()

txBox = slide.shapes.add_textbox(Inches(0.8), Inches(1.15), Inches(11.7), Inches(1.1))
tf = txBox.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
p.alignment = PP_ALIGN.CENTER
run = p.add_run()
run.text = "AI-Powered Real-Time Multi-Domain Geospatial\nIntelligence and Predictive Analytics Platform"
run.font.name = FONT_TITLE
run.font.size = Pt(34)
run.font.color.rgb = WHITE
run.font.bold = False

# Subtitle
txBox2 = slide.shapes.add_textbox(Inches(3.5), Inches(3.0), Inches(6.5), Inches(0.6))
tf2 = txBox2.text_frame
p2 = tf2.paragraphs[0]
p2.alignment = PP_ALIGN.CENTER
run2 = p2.add_run()
run2.text = "M.Tech Big Data Analytics  |  Semester 2 Project"
run2.font.name = FONT_TITLE
run2.font.size = Pt(20)
run2.font.bold = True
run2.font.color.rgb = WHITE

# Vertical divider line
line = slide.shapes.add_shape(
    MSO_SHAPE.RECTANGLE, Inches(7.5), Inches(4.6), Inches(0.02), Inches(1.8)
)
line.fill.solid()
line.fill.fore_color.rgb = WHITE
line.line.fill.background()

# Left: Student details
txBox3 = slide.shapes.add_textbox(Inches(1.5), Inches(4.6), Inches(5.5), Inches(1.8))
tf3 = txBox3.text_frame
tf3.word_wrap = True
p3 = tf3.paragraphs[0]
run3 = p3.add_run()
run3.text = "Presented By:"
run3.font.name = FONT_TITLE
run3.font.size = Pt(16)
run3.font.bold = True
run3.font.color.rgb = WHITE
p3b = tf3.add_paragraph()
run3b = p3b.add_run()
run3b.text = "Anil Kumar\nReg No: BL.SC.P2DSC25006"
run3b.font.name = FONT_TITLE
run3b.font.size = Pt(18)
run3b.font.color.rgb = WHITE

# Right: Guide/Institution
txBox4 = slide.shapes.add_textbox(Inches(7.8), Inches(4.6), Inches(4.5), Inches(1.8))
tf4 = txBox4.text_frame
tf4.word_wrap = True
p4 = tf4.paragraphs[0]
run4 = p4.add_run()
run4.text = "Under the Guidance of:"
run4.font.name = FONT_TITLE
run4.font.size = Pt(16)
run4.font.bold = True
run4.font.color.rgb = WHITE
p4b = tf4.add_paragraph()
run4b = p4b.add_run()
run4b.text = "[Guide Name]\nSchool of Computing, Bengaluru"
run4b.font.name = FONT_TITLE
run4b.font.size = Pt(18)
run4b.font.color.rgb = WHITE

# Date
txBox5 = slide.shapes.add_textbox(Inches(4.5), Inches(6.8), Inches(4), Inches(0.5))
tf5 = txBox5.text_frame
p5 = tf5.paragraphs[0]
p5.alignment = PP_ALIGN.CENTER
run5 = p5.add_run()
run5.text = "May 2026"
run5.font.name = FONT_TITLE
run5.font.size = Pt(14)
run5.font.color.rgb = WHITE

slide_num = 1

# ════════════════════════════════════════════════════════════
# SLIDE 2: OUTLINE
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Outline")
items = [
    "Introduction & Motivation",
    "Problem Statement & Research Gaps",
    "Objectives",
    "Literature Survey",
    "System Architecture & Design",
    "Kafka Streaming Pipeline",
    "ML Prediction Pipeline",
    "Feature Engineering",
    "Frontend Dashboard",
    "Technology Stack",
    "Implementation Details",
    "Results & Validation",
    "Performance Metrics",
    "Conclusion & Future Work",
    "References"
]
add_bullets(slide, items, top=Inches(1.15), font_size=17, spacing=Pt(3))
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 3: ABSTRACT
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Abstract")
abstract = (
    "This project presents a scalable, real-time multi-domain geospatial intelligence "
    "platform that unifies satellite tracking, aircraft surveillance, and weather monitoring "
    "into a single streaming architecture. The system ingests live data from public APIs "
    "(CelesTrak, OpenSky Network, Open-Meteo) through Apache Kafka, persists to PostGIS, "
    "and delivers predictive analytics via a modular ML service featuring GRU/LSTM trajectory "
    "forecasting, Spatio-Temporal Graph Convolutional Networks (STGCN) for density prediction, "
    "and Isolation Forest anomaly detection.\n\n"
    "The platform operates on a baseline-or-trained policy where physics-based and statistical "
    "baselines (SGP4 orbital propagation, dead-reckoning, robust z-score) are always active, "
    "with trained PyTorch models auto-upgrading inference without service restarts. A cinematic "
    "4-mode dashboard (Space 3D, Air 2D, Weather, Analytics) visualizes 126 satellites, 1,500+ "
    "aircraft, and 6 weather stations with predictive overlays at 20–24 fps. Apache Spark "
    "Structured Streaming adds scalable analytics including KMeans clustering, XGBoost risk "
    "scoring, and windowed aggregations."
)
add_body_text(slide, abstract, top=Inches(1.2), font_size=17)
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 4: PROBLEM STATEMENT
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Problem Statement")
add_body_text(slide, "Current geospatial monitoring systems suffer from critical limitations:",
              top=Inches(1.15), height=Inches(0.5), font_size=17, bold=True)
problems = [
    ("Domain Silos: ", "Satellite, aircraft, and weather systems operate independently with no unified view, preventing cross-domain correlation and holistic situational awareness."),
    ("Batch Processing Latency: ", "Traditional systems rely on periodic batch updates (minutes to hours), inadequate for time-critical applications like conjunction screening or airspace anomaly detection."),
    ("No Predictive Intelligence: ", "Existing platforms are purely observational — they show current state but cannot forecast trajectories, predict congestion, or detect anomalies in real-time."),
    ("Scalability Constraints: ", "Monolithic architectures cannot handle the throughput of 45,000+ daily flights and 8,000+ active satellites while maintaining sub-second data freshness."),
]
add_bullets(slide, problems, top=Inches(1.75), font_size=15, spacing=Pt(8))

# Research question
txBox = slide.shapes.add_textbox(Inches(0.8), Inches(5.7), Inches(11.5), Inches(0.8))
tf = txBox.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
run = p.add_run()
run.text = "Research Question: "
run.font.name = FONT_BODY
run.font.size = Pt(15)
run.font.bold = True
run.font.color.rgb = DARK_CRIMSON
run2 = p.add_run()
run2.text = "Can a unified distributed streaming platform deliver real-time multi-domain tracking AND predictive AI at production scale?"
run2.font.name = FONT_BODY
run2.font.size = Pt(15)
run2.font.italic = True
run2.font.color.rgb = DARK_GRAY
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 5: MOTIVATION
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Motivation")
add_body_text(slide, "Three converging trends make unified geospatial intelligence feasible:",
              top=Inches(1.15), height=Inches(0.4), font_size=17, bold=True)
items = [
    ("Public API Availability: ", "CelesTrak (free TLE data), OpenSky Network (ADS-B), Open-Meteo (weather forecasts), and RainViewer (radar imagery) provide real-time data without API keys."),
    ("Mature Streaming Infrastructure: ", "Apache Kafka enables decoupled, replay-capable, backpressure-aware event streaming; PostGIS provides native geospatial persistence with GiST spatial indexes."),
    ("Spatial-Temporal Deep Learning Maturity: ", "STGCN, LSTM/GRU, and Isolation Forest models are proven for spatial-temporal forecasting and anomaly detection, but have never been applied to a unified multi-domain streaming platform."),
]
add_bullets(slide, items, top=Inches(1.7), font_size=15, spacing=Pt(10))

# Context stats
txBox = slide.shapes.add_textbox(Inches(0.8), Inches(5.4), Inches(11.5), Inches(1.0))
tf = txBox.text_frame
tf.word_wrap = True
p = tf.paragraphs[0]
run = p.add_run()
run.text = "Context: "
run.font.name = FONT_BODY
run.font.size = Pt(14)
run.font.bold = True
run.font.color.rgb = DARK_CRIMSON
run2 = p.add_run()
run2.text = "45,000+ daily commercial flights  |  8,000+ active satellites  |  $520B annual weather losses (NOAA 2023)"
run2.font.name = FONT_BODY
run2.font.size = Pt(14)
run2.font.color.rgb = MED_GRAY
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 6: OBJECTIVES
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Objectives")
objectives = [
    "Design and implement a unified streaming architecture that ingests, processes, and visualizes satellite, aircraft, and weather data in real-time through Apache Kafka and PostGIS.",
    "Develop a modular ML inference service delivering trajectory forecasting (GRU/LSTM), density prediction (STGCN), and anomaly detection (Isolation Forest) every 20 seconds with physics-informed baselines always active.",
    "Build a cinematic 4-mode intelligence dashboard (Space 3D, Air 2D, Weather, Analytics) with predictive overlays, rendering 1,500+ entities at 20–24 fps via imperative WebGL updates.",
    "Implement a baseline-or-trained policy ensuring the system operates with physics/statistical baselines from day one, with zero-downtime auto-upgrade when trained models become available.",
    "Add a PySpark Structured Streaming analytics layer for scalable aggregation, KMeans congestion clustering, robust anomaly scoring, and XGBoost/GBT risk prediction.",
]
add_bullets(slide, objectives, top=Inches(1.2), font_size=15, spacing=Pt(8))
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 7: LITERATURE SURVEY (Part 1)
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Literature Survey")

headers = ["Category", "Key Work", "Year", "Contribution", "Limitation"]
rows = [
    ["Spatial-Temporal DL", "STGCN (Yu et al.)", "2018", "ChebNet graph conv + gated temporal conv", "Static road graph, no mobile nodes"],
    ["Spatial-Temporal DL", "T-GCN (Zhao et al.)", "2020", "GCN + GRU for traffic", "Fixed sensor graph, 2D only"],
    ["Spatial-Temporal DL", "DCRNN (Li et al.)", "2018", "Diffusion conv + seq2seq", "Directional road graphs only"],
    ["Trajectory Forecast", "LSTM (Hochreiter)", "1997", "Long-term memory gating", "Quadratic memory, sequential"],
    ["Trajectory Forecast", "GRU (Cho et al.)", "2014", "Simplified gating, fewer params", "Fixed hidden size"],
    ["Trajectory Forecast", "Mass-point aircraft", "2015", "Physics-based prediction", "Batch only, no streaming"],
]
add_table(slide, headers, rows, top=Inches(1.15), font_size=12,
          col_widths=[Inches(1.8), Inches(2.2), Inches(0.8), Inches(3.8), Inches(3.4)])
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 8: LITERATURE SURVEY (Part 2)
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Literature Survey (Continued)")

headers = ["Category", "Key Work", "Year", "Contribution", "Limitation"]
rows = [
    ["Anomaly Detection", "Isolation Forest (Liu)", "2008", "Random partition trees", "No temporal dependencies"],
    ["Anomaly Detection", "LOF (Breunig et al.)", "2000", "Local density outlier", "O(n²), no streaming support"],
    ["Anomaly Detection", "DAGMM (Zong et al.)", "2018", "Deep autoencoding GMM", "Offline batch training only"],
    ["Streaming Infra", "Kafka (Kreps et al.)", "2011", "Distributed commit log", "Originally designed for logs"],
    ["Streaming Infra", "Structured Streaming", "2018", "Micro-batch stream processing", "100ms+ latency floor"],
    ["Geospatial AI", "Real-Time GIS (Sun)", "2019", "Dynamic spatial visualization", "No ML, no multi-domain"],
]
add_table(slide, headers, rows, top=Inches(1.15), font_size=12,
          col_widths=[Inches(1.8), Inches(2.2), Inches(0.8), Inches(3.8), Inches(3.4)])
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 9: RESEARCH GAPS
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Research Gaps")

headers = ["Dimension", "State of the Art", "This Work"]
rows = [
    ["Domain Coverage", "Single domain (traffic OR maritime OR satellite)", "Tri-domain: satellite + aircraft + weather"],
    ["Data Freshness", "Batch processing (minutes to hours)", "Sub-second via Kafka + WebSocket"],
    ["Prediction Type", "Separate offline models per domain", "Unified 20s inference cycle across domains"],
    ["Graph Model", "Fixed sensor/road graphs", "Dynamic 288-cell spatial grid (15° resolution)"],
    ["Anomaly Detection", "Offline batch scoring", "Real-time every 20s (IF + robust z-score)"],
    ["Architecture", "Monolithic or proprietary", "7-container microservice, open architecture"],
    ["Baseline Policy", "Train-or-nothing", "Physics baselines always active, auto-upgrade"],
]
add_table(slide, headers, rows, top=Inches(1.15), font_size=13,
          col_widths=[Inches(2.0), Inches(4.5), Inches(5.5)])
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 10: EXISTING SYSTEM
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Existing Systems & Limitations")

add_body_text(slide, "Current commercial and research platforms:", top=Inches(1.15),
              height=Inches(0.4), font_size=17, bold=True)

headers = ["Platform", "Domain", "Capabilities", "Key Limitations"]
rows = [
    ["FlightAware / FlightRadar24", "Aircraft", "Real-time ADS-B tracking", "No prediction, no satellite/weather, proprietary"],
    ["Space-Track / CelesTrak", "Satellite", "TLE data, basic orbit display", "No streaming, no anomaly detection, batch only"],
    ["Weather.gov / Open-Meteo", "Weather", "Forecast APIs, radar imagery", "No cross-domain correlation, no ML integration"],
    ["ArcGIS / QGIS", "General GIS", "Spatial analysis tools", "No real-time streaming, no predictive AI"],
    ["Google Earth Engine", "Multi-source", "Large-scale geospatial analysis", "Batch processing, no sub-second updates"],
]
add_table(slide, headers, rows, top=Inches(1.7), font_size=12,
          col_widths=[Inches(2.5), Inches(1.5), Inches(3.5), Inches(4.5)])
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 11: PROPOSED SYSTEM
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Proposed System")

add_body_text(slide, "A unified real-time geospatial intelligence platform with predictive AI:",
              top=Inches(1.15), height=Inches(0.4), font_size=17, bold=True)

items = [
    ("Tri-Domain Unification: ", "Satellite (CelesTrak TLE + SGP4), Aircraft (OpenSky ADS-B + OAuth2), and Weather (Open-Meteo + RainViewer) ingested through a common TelemetryEnvelope contract."),
    ("Streaming-First Architecture: ", "Apache Kafka (5 topics) decouples ingestion, persistence, ML inference, and visualization with replay capability and backpressure handling."),
    ("Predictive Intelligence: ", "GRU/LSTM trajectory forecasting, STGCN density prediction on a 288-cell spatial grid, Isolation Forest anomaly detection, and pairwise conjunction screening — all publishing every 20 seconds."),
    ("Baseline-or-Trained Policy: ", "Physics baselines (SGP4, dead-reckoning) always active; trained PyTorch models auto-upgrade inference via shared file registry, zero service restarts."),
    ("Cinematic Dashboard: ", "4-mode visualization (Space 3D via CesiumJS, Air 2D via MapLibre, Weather, Analytics) with predictive overlays at 20–24 fps for 1,500+ simultaneous entities."),
    ("Spark Analytics Layer: ", "PySpark Structured Streaming for KMeans congestion hotspots, XGBoost risk scoring, robust-z anomaly scoring, and windowed aggregations."),
]
add_bullets(slide, items, top=Inches(1.7), font_size=14, spacing=Pt(6))
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 12: SYSTEM ARCHITECTURE (DIAGRAM)
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "System Architecture")

# Data Sources row
y_src = Inches(1.3)
sources = [("CelesTrak\nTLE+SGP4", TEAL), ("OpenSky\nADS-B+OAuth2", TEAL),
           ("Open-Meteo\nWeather API", TEAL), ("RainViewer\nRadar Tiles", TEAL)]
for i, (label, color) in enumerate(sources):
    add_shape_diagram_box(slide, label, Inches(0.4 + i * 3.2), y_src, Inches(2.6), Inches(0.7), color)

# Arrow down
for i in range(4):
    add_arrow(slide, Inches(1.4 + i * 3.2), Inches(2.05), Inches(0.4), Inches(0.35))

# Ingestion Layer
y_ing = Inches(2.45)
add_shape_diagram_box(slide, "Ingestion Layer  (3 Async Adapters  →  TelemetryEnvelope)", Inches(0.4), y_ing, Inches(12.3), Inches(0.6), RGBColor(0x44, 0x72, 0xC4))

# Arrow down
add_arrow(slide, Inches(6.2), Inches(3.1), Inches(0.4), Inches(0.35))

# Kafka
y_kafka = Inches(3.5)
add_shape_diagram_box(slide, "Apache Kafka  (5 Topics: satellite, aircraft, weather, predictions.satellite, predictions.aircraft)", Inches(0.4), y_kafka, Inches(12.3), Inches(0.6), RGBColor(0x23, 0x1F, 0x20))

# Three consumers below Kafka
y_cons = Inches(4.5)
# Arrow down to Backend
add_arrow(slide, Inches(2.5), Inches(4.15), Inches(0.35), Inches(0.3))
add_arrow(slide, Inches(6.3), Inches(4.15), Inches(0.35), Inches(0.3))
add_arrow(slide, Inches(10.2), Inches(4.15), Inches(0.35), Inches(0.3))

# Backend
add_shape_diagram_box(slide, "FastAPI Backend\nREST + WebSocket\nSnapshot Store", Inches(0.4), y_cons, Inches(3.8), Inches(0.9), CRIMSON)
# PostGIS
add_shape_diagram_box(slide, "PostgreSQL + PostGIS\nTelemetry + ML Tables\nSpatial Indexes", Inches(4.5), y_cons, Inches(3.8), Inches(0.9), RGBColor(0x33, 0x63, 0x91))
# ML Service
add_shape_diagram_box(slide, "ML Service (geo-ml)\nGRU/LSTM + STGCN\nIsolation Forest", Inches(8.6), y_cons, Inches(4.1), Inches(0.9), RGBColor(0x6D, 0x2E, 0x46))

# Arrow down to frontend
add_arrow(slide, Inches(2.0), Inches(5.45), Inches(0.35), Inches(0.3))

# Frontend + Spark
y_front = Inches(5.8)
add_shape_diagram_box(slide, "React 18 Dashboard  |  CesiumJS 3D  |  MapLibre GL 2D  |  Recharts", Inches(0.4), y_front, Inches(7.5), Inches(0.65), RGBColor(0x0A, 0x11, 0x28))
add_shape_diagram_box(slide, "PySpark Streaming\nAnalytics Layer", Inches(8.6), y_front, Inches(4.1), Inches(0.65), RGBColor(0xED, 0x7D, 0x31))

add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 13: WORKFLOW / DATA FLOW DIAGRAM
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Data Flow & Processing Pipeline")

# Three planes
add_body_text(slide, "Three Data Planes:", top=Inches(1.15), height=Inches(0.4),
              font_size=17, bold=True, color=DARK_CRIMSON)

# Telemetry Plane
y = Inches(1.7)
add_shape_diagram_box(slide, "TELEMETRY PLANE", Inches(0.4), y, Inches(2.0), Inches(0.45), CRIMSON)
steps_t = ["Data Sources", "Adapters", "Kafka Topics", "Backend Bridge", "Snapshot Store\n+ PostGIS", "WebSocket\nFan-out"]
for i, s in enumerate(steps_t):
    x = Inches(2.6 + i * 1.7)
    add_shape_diagram_box(slide, s, x, y, Inches(1.5), Inches(0.7 if '\n' in s else 0.45), ACCENT_BLUE)
    if i < len(steps_t) - 1:
        add_right_arrow(slide, x + Inches(1.5), y + Inches(0.1), Inches(0.2), Inches(0.25))

# Prediction Plane
y = Inches(3.0)
add_shape_diagram_box(slide, "PREDICTION PLANE", Inches(0.4), y, Inches(2.0), Inches(0.45), CRIMSON)
steps_p = ["ML State Cache", "Forecasting", "Density Grid", "Conjunctions", "Anomalies", "Kafka + DB"]
for i, s in enumerate(steps_p):
    x = Inches(2.6 + i * 1.7)
    add_shape_diagram_box(slide, s, x, y, Inches(1.5), Inches(0.45), RGBColor(0x6D, 0x2E, 0x46))
    if i < len(steps_p) - 1:
        add_right_arrow(slide, x + Inches(1.5), y + Inches(0.1), Inches(0.2), Inches(0.25))

# Feature Plane
y = Inches(4.1)
add_shape_diagram_box(slide, "FEATURE PLANE", Inches(0.4), y, Inches(2.0), Inches(0.45), CRIMSON)
steps_f = ["PostGIS History", "Entity Sequences", "Density Series", "Sliding Windows", "Training\nPipeline"]
for i, s in enumerate(steps_f):
    x = Inches(2.6 + i * 1.9)
    add_shape_diagram_box(slide, s, x, y, Inches(1.7), Inches(0.7 if '\n' in s else 0.45), TEAL)
    if i < len(steps_f) - 1:
        add_right_arrow(slide, x + Inches(1.7), y + Inches(0.1), Inches(0.2), Inches(0.25))

# Bottom note
add_body_text(slide, "ML inference cycle runs every 20 seconds. Frontend polls predictions at 15s. WebSocket telemetry throttled at 100ms.",
              top=Inches(5.4), height=Inches(0.5), font_size=13, color=MED_GRAY, align=PP_ALIGN.CENTER)

add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 14: TECHNOLOGY STACK
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Technology Stack")

headers = ["Layer", "Technology", "Purpose"]
rows = [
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
]
add_table(slide, headers, rows, top=Inches(1.15), font_size=12,
          col_widths=[Inches(1.8), Inches(4.5), Inches(5.7)])
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 15: DATASET DESCRIPTION
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Dataset Description")

headers = ["Data Source", "Domain", "Update Rate", "Volume", "Key Fields"]
rows = [
    ["CelesTrak (TLE + SGP4)", "Satellite", "~10s × 100 sats", "~600 events/min", "NORAD ID, lat, lon, alt_km, velocity_kms, heading"],
    ["OpenSky Network (ADS-B)", "Aircraft", "~60s polling", "500–1,500 aircraft/batch", "ICAO24, callsign, lat, lon, alt_m, velocity_ms, heading, vertical_rate"],
    ["Open-Meteo (Forecast API)", "Weather", "~300s × 6 cities", "~1.2 events/min", "Station code, temp, humidity, wind_speed, wind_dir, pressure"],
    ["RainViewer (Radar Tiles)", "Weather Overlay", "~10 min frames", "8 animated frames", "Radar reflectivity tile URLs, timestamps"],
]
add_table(slide, headers, rows, top=Inches(1.15), font_size=12,
          col_widths=[Inches(2.5), Inches(1.3), Inches(1.8), Inches(2.2), Inches(4.2)])

add_body_text(slide, "All data sources are publicly accessible and keyless (except OpenSky which uses optional OAuth2 client-credentials for higher rate limits). No API keys are hardcoded or required at runtime.",
              top=Inches(4.5), font_size=14, color=MED_GRAY)
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 16: METHODOLOGY
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Methodology")

items = [
    ("Phase 1 — Core Infrastructure: ", "FastAPI backend, Kafka + Zookeeper, PostgreSQL/PostGIS, Docker Compose with health checks, TelemetryEnvelope contract."),
    ("Phase 2 — Live Ingestion: ", "Three async adapters (CelesTrak SGP4, OpenSky ADS-B, Open-Meteo) producing to Kafka. Backend persistence consumer, snapshot store, WebSocket fan-out."),
    ("Phase 3 — Cinematic Dashboard: ", "Mode-switched UI: Space (CesiumJS 3D), Air (MapLibre 2D, imperative rAF at 20–24 fps), Weather (RainViewer radar + temp heatmap + 280-particle wind field), Analytics."),
    ("Phase 4 — Predictive AI: ", "ML module with GRU/LSTM, STGCN, Isolation Forest + 7 physics/statistical baselines. 20s inference cycle, prediction Kafka topics, predictive overlays, OpenSky OAuth2."),
    ("Phase 5 — Spark Analytics: ", "PySpark Structured Streaming: windowed aggregates, KMeans congestion hotspots, MAD-based anomaly scoring, XGBoost/GBT risk prediction. Additive analytics.* PostGIS schema."),
]
add_bullets(slide, items, top=Inches(1.2), font_size=14, spacing=Pt(8))
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 17: ALGORITHMS (ML Models)
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Algorithms & ML Models")

headers = ["Task", "Baseline (Always Active)", "Trained Model", "Key Details"]
rows = [
    ["Satellite Trajectory", "SGP4 orbital propagation", "GRU/LSTM Forecaster", "90-min horizon, 5-min steps, 4 features"],
    ["Aircraft Trajectory", "Great-circle dead-reckoning", "GRU/LSTM Forecaster", "30-min horizon, 5-min steps, 5 features"],
    ["Satellite Density", "Propagate-and-rebin", "STGCN (288 nodes)", "15° grid, 12×24 cells, spectral graph conv"],
    ["Aircraft Density", "Dead-reckon-and-rebin", "STGCN (288 nodes)", "D^(-½)(A+I)D^(-½) normalised adjacency"],
    ["Satellite Anomaly", "Robust z-score (≥ 3.5)", "Isolation Forest (128 trees)", "Features: altitude_km, velocity_kms"],
    ["Aircraft Anomaly", "Robust z-score (≥ 3.5)", "Isolation Forest (128 trees)", "Features: alt_m, velocity_ms, vertical_rate"],
    ["Conjunction Screen", "Pairwise ECEF distance", "— (analytic only)", "50km threshold, risk = 0.65×prox + 0.35×imm"],
]
add_table(slide, headers, rows, top=Inches(1.15), font_size=11,
          col_widths=[Inches(2.0), Inches(2.8), Inches(2.8), Inches(4.4)])
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 18: MODULE-WISE DESIGN
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Module-wise Design")

headers = ["Module", "Container", "Key Components"]
rows = [
    ["Ingestion", "geo-ingestion", "satellite_adapter (SGP4), aircraft_adapter (OAuth2), weather_adapter"],
    ["Backend", "geo-backend", "FastAPI REST/WS, PersistenceWriter, SnapshotStore, PredictionStore, KafkaBridge"],
    ["ML Inference", "geo-ml", "SatellitePredictor, AircraftPredictor, ModelRegistry, baselines.py (7 functions)"],
    ["ML Training", "Host-side", "train_lstm.py, train_stgcn.py, anomaly.py (IF fit), retrain.py orchestrator"],
    ["Database", "geo-postgres", "PostGIS 3.4, satellite/aircraft/weather tables, prediction_log, density_snapshot"],
    ["Streaming", "geo-kafka + geo-zookeeper", "5 Kafka topics, 2 consumer groups, dual listeners (internal/external)"],
    ["Frontend", "geo-frontend", "React 18 + Vite 5, 4 modes, 8 custom hooks, imperative rAF rendering"],
    ["Spark Analytics", "geo-spark", "4 streaming jobs, analytics.* schema, XGBoost/GBT risk model"],
]
add_table(slide, headers, rows, top=Inches(1.15), font_size=12,
          col_widths=[Inches(1.8), Inches(2.5), Inches(7.7)])
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 19: IMPLEMENTATION DETAILS
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Implementation Details")

items = [
    ("Kafka Pipeline: ", "5 topics (geo.satellite.telemetry, geo.aircraft.telemetry, geo.weather.observations, geo.predictions.satellite, geo.predictions.aircraft). Idempotent producers, earliest offset reset, 50ms linger batching."),
    ("Backend Bridge Pattern: ", "Kafka consumer → in-memory snapshot store → PostGIS persistence writer (200-event flush) → WebSocket fan-out (100ms throttle)."),
    ("ML Inference Cycle (20s): ", "Snapshot state → Trajectory forecasting → Density grid (288 cells) → Conjunction screening (pairwise ECEF, 50km) → Anomaly scoring → Publish to Kafka + PostGIS."),
    ("Model Hot-Swap: ", "ModelRegistry monitors file timestamps. Trainer writes .pt/.pkl + .json metadata to shared volume. Next inference cycle (<=20s) lazy-loads torch, builds model, caches. Zero restarts."),
    ("Frontend Performance: ", "WS frame → 100ms throttle → React state → truthRef → requestAnimationFrame loop @20–24fps → imperative source.setData(). React does NOT re-render the map."),
    ("OpenSky OAuth2: ", "Client-credentials flow, cached Bearer tokens with 30s refresh buffer, 401 retry, exponential 429 backoff (45→600s capped)."),
]
add_bullets(slide, items, top=Inches(1.2), font_size=13, spacing=Pt(6))
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 20: EXPERIMENTAL SETUP
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Experimental Setup")

items = [
    ("Infrastructure: ", "Docker Compose with 7 containers (geo-zookeeper, geo-kafka, geo-postgres, geo-ingestion, geo-backend, geo-ml, geo-frontend) + geo-spark for analytics."),
    ("Runtime Environment: ", "Python 3.11 (backend, ingestion, ML), PostgreSQL 16 + PostGIS 3.4, Apache Kafka 7.7.0, PySpark 3.5.2, React 18 + Vite 5, Nginx 1.27."),
    ("Data Volume: ", "126 live satellites tracked, 1,512 aircraft per snapshot, 6 weather stations. ~600 satellite events/min, ~1,500 aircraft events/60s, ~1.2 weather events/min."),
    ("ML Configuration: ", "Inference interval: 20s. Satellite: 90-min horizon, 5-min steps. Aircraft: 30-min horizon, 5-min steps. Density grid: 15° resolution, 288 cells (12×24). Conjunction threshold: 50km."),
    ("Validation: ", "All tests conducted against live running stack with real data streams. 12-item validation checklist covering container health, API responses, ML predictions, dashboard rendering, and performance."),
]
add_bullets(slide, items, top=Inches(1.2), font_size=14, spacing=Pt(8))
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 21: RESULTS & ANALYSIS
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Results & Analysis")

headers = ["Metric", "Satellite Domain", "Aircraft Domain"]
rows = [
    ["Entities Tracked", "126 satellites", "1,512 aircraft (1,198 airborne)"],
    ["Forecasts per Cycle", "100 (90-min horizon)", "459 (30-min horizon, 739 stale filtered)"],
    ["Anomalies per Cycle", "5 (e.g., INTERCOSMOS, SL-14 R/B)", "121 (unusual altitude/velocity/rate)"],
    ["Conjunctions", "0 (50km threshold)", "—"],
    ["Active Forecaster", "SGP4 physics baseline", "Dead-reckoning baseline"],
    ["Active Density Model", "Propagation-based", "Propagation-based"],
    ["Active Anomaly Model", "Robust z-score", "Robust z-score"],
    ["Inference Latency", "< 1s per cycle", "< 1s per cycle"],
    ["Publish Interval", "~20s", "~20s"],
]
add_table(slide, headers, rows, top=Inches(1.15), font_size=12,
          col_widths=[Inches(2.8), Inches(4.6), Inches(4.6)])
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 22: PERFORMANCE METRICS
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Performance Metrics")

headers = ["Component", "Metric", "Value"]
rows = [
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
]
add_table(slide, headers, rows, top=Inches(1.15), font_size=12,
          col_widths=[Inches(2.0), Inches(3.5), Inches(6.5)])
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 23: DASHBOARD SCREENSHOTS
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Dashboard Visualization")

# 4 placeholder boxes for the 4 modes
add_placeholder_box(slide, "Space Mode\n3D CesiumJS Globe\nSatellite Orbits + Density Grid\n+ Anomaly Halos + AI Risk Panel",
                    Inches(0.4), Inches(1.2), Inches(5.9), Inches(2.5))
add_placeholder_box(slide, "Air Mode\n2D MapLibre GL\n1,500+ Aircraft + Congestion Heatmap\n+ Forecast Trajectories",
                    Inches(6.6), Inches(1.2), Inches(5.9), Inches(2.5))
add_placeholder_box(slide, "Weather Mode\nRainViewer Radar + Temp Heatmap\n+ 280-Particle Wind Field\n+ Opacity Controls",
                    Inches(0.4), Inches(3.9), Inches(5.9), Inches(2.5))
add_placeholder_box(slide, "Analytics Mode\n14-Panel AI Ops Intelligence Center\nModel Status + Alert Feed\n+ Timeline Replay",
                    Inches(6.6), Inches(3.9), Inches(5.9), Inches(2.5))
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 24: ADVANTAGES
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Advantages")

items = [
    "First open-architecture platform unifying satellite, aircraft, and weather domains into a single streaming pipeline with real-time predictive AI.",
    "Baseline-or-trained policy ensures operational value from day one — physics baselines (SGP4, dead-reckoning) work without any ML training, while trained models auto-upgrade seamlessly.",
    "Sub-second data freshness via Kafka + WebSocket, versus minutes/hours in batch systems. Near-zero consumer lag across all 5 topics.",
    "Handles 1,500+ simultaneous entities at 20–24 fps through imperative requestAnimationFrame rendering without React re-render overhead.",
    "Modular microservice architecture (7 Docker containers) enables independent scaling, fault isolation, and technology upgrades per service.",
    "Zero-downtime model upgrade: trainer writes to shared registry volume, inference picks up within 20s, frontend reflects within 15s — no service restarts.",
    "Cross-domain correlation capabilities: weather impact on airspace, conjunction risk with traffic density, anomaly detection across all domains.",
]
add_bullets(slide, items, top=Inches(1.2), font_size=14, spacing=Pt(6))
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 25: LIMITATIONS
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Limitations")

items = [
    "All ML models currently operate on baselines only — trained PyTorch models (GRU/LSTM, STGCN) require sufficient data accumulation (30+ days for STGCN) and scheduled offline training.",
    "Single Kafka broker with 1 partition per topic — production deployment needs multi-broker KRaft cluster with replication for fault tolerance.",
    "Weather domain lacks predictive intelligence — weather_forecaster LSTM and weather_anomaly detection are roadmap items requiring NWP data beyond free APIs.",
    "No production observability stack — Prometheus, Grafana, OpenTelemetry, and Sentry are planned but not yet implemented.",
    "Anomaly detection is statistical, not operational — flagged entities are filtering hints, not ground truth. Severity thresholds need re-tuning for different deployment scales.",
    "Frontend supports a single user viewport — no multi-user, per-user dashboards, or collaborative workflows yet.",
]
add_bullets(slide, items, top=Inches(1.2), font_size=14, spacing=Pt(8))
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 26: FUTURE ENHANCEMENTS
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Future Enhancements")

add_body_text(slide, "Near-Term (3–6 months)", top=Inches(1.15), height=Inches(0.35),
              font_size=16, bold=True, color=DARK_CRIMSON)
near = [
    "Nightly retraining schedule (aircraft_anomaly Isolation Forest first)",
    "Weather predictive intelligence (LSTM forecaster + weather anomaly)",
    "Production observability: Prometheus + Grafana + Sentry + OpenTelemetry",
]
add_bullets(slide, near, top=Inches(1.55), font_size=13, spacing=Pt(3))

add_body_text(slide, "Medium-Term (6–18 months)", top=Inches(3.1), height=Inches(0.35),
              font_size=16, bold=True, color=DARK_CRIMSON)
med = [
    "Dynamic GNN replacing static spatial grid for graph-based predictions",
    "Aircraft route inference (callsign + heading + altitude → destination)",
    "Full historical replay over arbitrary time windows with time slider",
]
add_bullets(slide, med, top=Inches(3.5), font_size=13, spacing=Pt(3))

add_body_text(slide, "Long-Term (18+ months)", top=Inches(4.9), height=Inches(0.35),
              font_size=16, bold=True, color=DARK_CRIMSON)
long_term = [
    "Reinforcement learning for predictive airspace management",
    "Edge intelligence deployment (TFLite/ONNX for edge nodes)",
    "Real STGCN training after 30+ days of density_snapshot accumulation",
    "Federated learning across distributed geospatial monitoring nodes",
]
add_bullets(slide, long_term, top=Inches(5.3), font_size=13, spacing=Pt(3))
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 27: CONCLUSION
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "Conclusion")

items = [
    ("Unified Three Domains: ", "Successfully integrated satellite tracking (CelesTrak), aircraft surveillance (OpenSky), and weather monitoring (Open-Meteo) through a common TelemetryEnvelope contract and Apache Kafka streaming pipeline."),
    ("Streams at Scale: ", "Demonstrated real-time processing of 126 satellites, 1,512 aircraft, and 6 weather stations with near-zero Kafka consumer lag and sub-second data freshness via 5 topics and WebSocket fan-out."),
    ("Delivers Predictive AI: ", "Implemented a complete ML inference service publishing 100 satellite and 459 aircraft forecasts every 20 seconds, with trajectory forecasting, density prediction, anomaly detection, and conjunction screening."),
    ("Operates Honestly: ", "Baseline-or-trained policy ensures physics baselines (SGP4, dead-reckoning, robust z-score) work from day one, with transparent model labeling and zero-downtime auto-upgrade path."),
    ("Visualises Intelligently: ", "4-mode cinematic dashboard renders 1,500+ entities at 20–24 fps with predictive overlays, a 14-panel AI Ops Intelligence Center, and cross-domain correlation capabilities."),
]
add_bullets(slide, items, top=Inches(1.2), font_size=14, spacing=Pt(8))
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 28: REFERENCES
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_title_bar(slide, "References")

refs = [
    "[1]  Yu, B., Yin, H., and Zhu, Z., \"Spatio-Temporal Graph Convolutional Networks,\" IJCAI, 2018.",
    "[2]  Zhao, L. et al., \"T-GCN: A Temporal Graph Convolutional Network for Traffic Prediction,\" IEEE Trans., 2020.",
    "[3]  Li, Y. et al., \"Diffusion Convolutional Recurrent Neural Network,\" ICLR, 2018.",
    "[4]  Hochreiter, S. and Schmidhuber, J., \"Long Short-Term Memory,\" Neural Computation, 1997.",
    "[5]  Cho, K. et al., \"Learning Phrase Representations using RNN Encoder-Decoder,\" EMNLP, 2014.",
    "[6]  Alligier, R. et al., \"Mass-Point Aircraft Model for Trajectory Prediction,\" 2015.",
    "[7]  Liu, F. T. et al., \"Isolation Forest,\" IEEE ICDM, 2008.",
    "[8]  Breunig, M. et al., \"LOF: Identifying Density-Based Local Outliers,\" SIGMOD, 2000.",
    "[9]  Kreps, J. et al., \"Kafka: A Distributed Messaging System for Log Processing,\" NetDB, 2011.",
    "[10] Zaharia, M. et al., \"Structured Streaming,\" SIGMOD, 2018.",
    "[11] Sun, Z. et al., \"Real-Time GIS for Dynamic Mapping,\" ISPRS, 2019.",
    "[12] LeCun, Y. et al., \"Deep Learning,\" Nature, 2015.",
]

txBox = slide.shapes.add_textbox(Inches(0.5), Inches(1.15), Inches(12.0), Inches(5.5))
tf = txBox.text_frame
tf.word_wrap = True
for i, ref in enumerate(refs):
    if i == 0:
        p = tf.paragraphs[0]
    else:
        p = tf.add_paragraph()
    p.space_after = Pt(4)
    p.alignment = PP_ALIGN.JUSTIFY
    run = p.add_run()
    run.text = ref
    run.font.name = FONT_BODY
    run.font.size = Pt(14)
    run.font.color.rgb = DARK_GRAY
add_footer(slide, slide_num)

# ════════════════════════════════════════════════════════════
# SLIDE 29: THANK YOU
# ════════════════════════════════════════════════════════════
slide_num += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
# Full crimson background
bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_WIDTH, SLIDE_HEIGHT)
bg.fill.solid()
bg.fill.fore_color.rgb = CRIMSON
bg.line.fill.background()

txBox = slide.shapes.add_textbox(Inches(3), Inches(2.5), Inches(7), Inches(1.5))
tf = txBox.text_frame
p = tf.paragraphs[0]
p.alignment = PP_ALIGN.CENTER
run = p.add_run()
run.text = "Thank You"
run.font.name = FONT_TITLE
run.font.size = Pt(60)
run.font.bold = True
run.font.color.rgb = WHITE

txBox2 = slide.shapes.add_textbox(Inches(2), Inches(4.3), Inches(9), Inches(1.5))
tf2 = txBox2.text_frame
tf2.word_wrap = True
p2 = tf2.paragraphs[0]
p2.alignment = PP_ALIGN.CENTER
run2 = p2.add_run()
run2.text = "Questions & Discussion"
run2.font.name = FONT_TITLE
run2.font.size = Pt(28)
run2.font.color.rgb = WHITE

p3 = tf2.add_paragraph()
p3.alignment = PP_ALIGN.CENTER
p3.space_before = Pt(20)
run3 = p3.add_run()
run3.text = "School of Computing, Bengaluru"
run3.font.name = FONT_TITLE
run3.font.size = Pt(18)
run3.font.color.rgb = WHITE

# ── Save ──
output_path = r"D:\M.TECH\SEM-2\BD\Project\docs\Project_Final_Presentation.pptx"
prs.save(output_path)
print(f"Presentation saved to: {output_path}")
print(f"Total slides: {slide_num}")
