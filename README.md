# FLAP – three-part workflow

Windows / Python 3.12

    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python main.py

Load STL/OBJ/PLY in mm with length along X. Run Fill all holes on the original scan. This caps all simple boundaries within 0.1 mm of their fitted plane. Inspect intentional openings first. The target is a face count. Failed accuracy or topology checks retry with more faces, then keep the repaired mesh. Check report.json. Error is sampled, not a certified bound. The joints have zero clearance. Output requires three individual closed solids. Run test_pipeline.py for smoke tests.

### Half-lap joints and K2 Plus

Hover over the scan for XYZ in mm. Enable Draw cut and drag with the left button between two points on the surface. Release to fill both XYZ rows and advance to the other cut. The segment defines the direction of an extended cut. A red stroke means the pointer is off the surface. Releasing just past an edge snaps back to the scan. Escape or releasing far away keeps the previous points. The persistent line shows the recorded endpoints even when the two cuts cannot yet be combined. Check the preview warning before export. Turn Draw cut off to rotate.

Set Overlap in mm (default 10). Automatic mode cuts at X thirds. In Manual XYZ select two endpoints per joint by right-clicking or typing. Rotate with left drag, pan with middle drag and zoom with the wheel. The orange and teal pairs show strip boundaries, not the internal seam. The line through the two points extends across the scan. Keep the strips separate and avoid ribs, holes and folds.

With Y travel and zero tilt, the scan should run along X with the outer surface facing +Z. Tilt rotates the thickness direction about Travel. For X travel the through axis starts at Y, for Z it starts at X. The higher side along the through axis belongs to the right part. The lower side belongs to the left. Use a single wall with nearly constant thickness. The interface approximates the mid-surface with 1 mm ray sampling and nearest valid samples for missing rays. No glue clearance is subtracted. Inspect the seam and print a test coupon first.

flap_part files retain assembly coordinates. K2 files are individual alternatives rotated to fit the nominal 350 mm cube, one print per file. The rotation search checks vertex bounds, not adhesion, supports or brim. Check the slicer. Missing K2 files mean no orientation was found for that part. See report.json for transforms and dimensions. Nonplanar hole repair remains limited.

## Original notes (legacy workflow)
# 7hour
from youtube chanel

Run main.py in PyCharm to see progress and tracebacks in Run. The same messages are saved to logs/flap.log beside main.py with three rotated backups. Logs include local file paths and sample XYZ coordinates. Run python check_logs.py to test error reporting on an intentionally invalid mesh.
