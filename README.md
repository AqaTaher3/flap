# FLAP – three-part workflow

Windows / Python 3.12

    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python main.py

Load STL/OBJ/PLY in mm with length along X. Run Fill all holes on the original scan. This caps all simple boundaries within 0.1 mm of their fitted plane. Inspect intentional openings first. The target is a face count. Failed accuracy or topology checks retry with more faces, then keep the repaired mesh. Check report.json. Error is sampled, not a certified bound. Cuts alternate across Y with zero clearance. Output requires three individual closed solids. Run test_pipeline.py for smoke tests.

### Manual cuts

Check Manual cuts and enter the absolute X coordinates for each cut at minimum Y (Start) and maximum Y (End), in mm. Use equal start and end values for a parallel joint. The first and last bands stay at the entered X values. Interior bands follow linear interpolation with every second band shifted toward negative X by twice the offset. Use at least three bands. Leave unchecked for automatic thirds.

## Original notes (legacy workflow)
# 7hour
from youtube chanel

