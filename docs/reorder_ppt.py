"""
Reorder slides in the enhanced PPT to correct positions.
Current order (42 slides) needs fixing - some new slides are after Thank You.
"""

from pptx import Presentation
from pptx.oxml.ns import qn

SRC = r"D:\M.TECH\SEM-2\BD\Project\docs\Project_Final_Presentation.pptx"
prs = Presentation(SRC)

# Current slide titles (for reference, 0-indexed):
# 0: Title
# 1: Outline
# 2: Abstract
# 3: Problem Statement
# 4: Motivation
# 5: Objectives
# 6: Literature Survey
# 7: Literature Survey (Continued)
# 8: Research Gaps
# 9: Existing Systems
# 10: Proposed System
# 11: System Architecture
# 12: Backend Internal Architecture    <-- NEW (correct, after arch)
# 13: REST API Endpoints               <-- NEW (correct, after backend)
# 14: WebSocket Channels               <-- NEW (correct, after API)
# 15: Data Flow & Processing Pipeline
# 16: Technology Stack
# 17: Dataset Description
# 18: Methodology
# 19: Kafka Pipeline Internal          <-- NEW (should be after Data Flow=15, not after Methodology=18)
# 20: Algorithms & ML Models
# 21: Module-wise Design
# 22: Implementation Details
# 23: PostGIS Database Schema          <-- NEW (should be after Dataset=17)
# 24: Experimental Setup
# 25: Results & Analysis
# 26: Performance Metrics
# 27: ML Inference Internals           <-- NEW (should be after Algorithms=20)
# 28: Model Registry                   <-- NEW (should be after ML Inference=27)
# 29: Dashboard Visualization
# 30: Advantages
# 31: Limitations
# 32: Future Enhancements
# 33: Ingestion Adapters Internals     <-- NEW (should be after Implementation=22)
# 34: Spark Analytics Internals        <-- NEW (should be after Ingestion=33)
# 35: Conclusion
# 36: References
# 37: Thank You
# 38: Docker Infrastructure            <-- NEW (should be after Experimental Setup=24)
# 39: Live Validation Evidence         <-- NEW (should be after Results)
# 40: API Response Samples             <-- NEW (should be after Validation)
# 41: Frontend Rendering Pipeline      <-- NEW (should be after Dashboard=29)

# Desired order (by current 0-based index):
desired = [
    0,   # Title
    1,   # Outline
    2,   # Abstract
    3,   # Problem Statement
    4,   # Motivation
    5,   # Objectives
    6,   # Literature Survey
    7,   # Literature Survey (Continued)
    8,   # Research Gaps
    9,   # Existing Systems
    10,  # Proposed System
    11,  # System Architecture
    12,  # Backend Internal Architecture (NEW)
    13,  # REST API Endpoints (NEW)
    14,  # WebSocket Channels (NEW)
    15,  # Data Flow & Processing Pipeline
    19,  # Kafka Pipeline Internal (NEW - moved here after Data Flow)
    16,  # Technology Stack
    17,  # Dataset Description
    23,  # PostGIS Database Schema (NEW - moved here after Dataset)
    18,  # Methodology
    20,  # Algorithms & ML Models
    27,  # ML Inference Internals (NEW - moved here after Algorithms)
    28,  # Model Registry (NEW - moved here after ML Inference)
    21,  # Module-wise Design
    22,  # Implementation Details
    33,  # Ingestion Adapters Internals (NEW - moved here after Implementation)
    34,  # Spark Analytics Internals (NEW - moved here after Ingestion)
    24,  # Experimental Setup
    38,  # Docker Infrastructure (NEW - moved here after Experimental Setup)
    25,  # Results & Analysis
    26,  # Performance Metrics
    39,  # Live Validation Evidence (NEW - moved here after Performance)
    40,  # API Response Samples (NEW - moved here after Validation)
    29,  # Dashboard Visualization
    41,  # Frontend Rendering Pipeline (NEW - moved here after Dashboard)
    30,  # Advantages
    31,  # Limitations
    32,  # Future Enhancements
    35,  # Conclusion
    36,  # References
    37,  # Thank You
]

assert len(desired) == 42, f"Expected 42, got {len(desired)}"
assert set(desired) == set(range(42)), f"Missing or duplicate indices"

# Reorder using XML
sldIdLst = prs.element.find(qn('p:sldIdLst'))
sldIds = list(sldIdLst)
reordered = [sldIds[i] for i in desired]
for child in list(sldIdLst):
    sldIdLst.remove(child)
for elem in reordered:
    sldIdLst.append(elem)

# Renumber footers
for i, slide in enumerate(prs.slides):
    slide_num = i + 1
    for shape in slide.shapes:
        if hasattr(shape, 'text') and shape.text_frame:
            if shape.left < 150000 and shape.top > 5900000:  # bottom-left area in EMU
                for para in shape.text_frame.paragraphs:
                    for run in para.runs:
                        t = run.text.strip()
                        if t.isdigit() or t == "":
                            run.text = str(slide_num)

prs.save(SRC)
print("Reordered successfully!")
print(f"Total slides: {len(prs.slides)}")

for i, slide in enumerate(prs.slides):
    title = ""
    for shape in slide.shapes:
        if hasattr(shape, 'text') and shape.text.strip():
            t = shape.text.strip()[:65]
            title = t
            break
    print(f"  {i+1:2d}. {title}")
