# FLAP – three-part workflow

Windows / Python 3.12

    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python main.py

Load STL/OBJ/PLY in mm with length along X. Run Fill all holes on the original scan. This caps all simple boundaries within 0.1 mm of their fitted plane. Inspect intentional openings first. The target is a face count. Failed accuracy or topology checks retry with more faces, then keep the repaired mesh. Check report.json. Error is sampled, not a certified bound. Cuts alternate across Y with zero clearance. Output requires three individual closed solids. Run test_pipeline.py for smoke tests.

### Live XYZ cuts

Install the updated requirements including VTK. Rotate with left drag, pan with middle drag and zoom with the wheel. Top, Front, Side and Iso reset the view. The display uses the full mesh and a spatial index for picking. Orange and teal sheets show the cutters, not the final Boolean result.

Enable Manual XYZ and enter four XYZ positions in millimetres or right-click on the visible scan. The selector advances after each hit. Select any endpoint again to replace it. Coordinates are applied on Enter or focus loss.

Travel selects the direction along which bands progress. For Y travel at zero tilt, X sets the lateral position and Z is the through direction. Tilt rotates the through direction about the travel axis, so depth affects the cut at nonzero tilt. X travel uses Z as lateral and Y as through, Z travel uses Y as lateral and X as through. Both cuts share this orientation. For best results choose opposite edges along Travel. First and last bands extend to the bounding box, passing through the specified points. Interior bands alternate with a 2 × offset shift. Cut 1 must precede cut 2 along the lateral direction. Automatic mode still uses X thirds.

Only simple, nearly planar holes can be capped. Open scans can be inspected before repair. Export requires a valid repaired solid.

## Original notes (legacy workflow)
# 7hour
from youtube chanel

