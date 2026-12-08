import os
import shutil
import tempfile
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox

# ======================================
# SETTINGS
# ======================================

RATIO = 0.10

# ======================================
# SELECT FILES
# ======================================

root = tk.Tk()
root.withdraw()

input_file = filedialog.askopenfilename(
    title="Select scanned STL file",
    filetypes=[("STL files", "*.stl")]
)

if not input_file:
    raise SystemExit("No STL selected.")

output_file = os.path.splitext(input_file)[0] + "_10pct.stl"

# Find Blender
blender = shutil.which("blender")

if not blender:
    blender = filedialog.askopenfilename(
        title="Select blender.exe",
        filetypes=[("Blender executable", "blender.exe")]
    )

if not blender:
    raise SystemExit("Blender not found.")

# ======================================
# BLENDER PROCESSING SCRIPT
# ======================================

blender_script = r'''
import bpy
import sys
import os

args = sys.argv[sys.argv.index("--") + 1:]

input_file = args[0]
output_file = args[1]
ratio = float(args[2])

# Import STL
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

if hasattr(bpy.ops.wm, "stl_import"):
    bpy.ops.wm.stl_import(filepath=input_file)
else:
    bpy.ops.import_mesh.stl(filepath=input_file)

objects = [
    obj for obj in bpy.context.selected_objects
    if obj.type == 'MESH'
]

if not objects:
    raise Exception("No mesh found in STL.")

# Join imported meshes if necessary
if len(objects) > 1:
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()

obj = objects[0]

original_v = len(obj.data.vertices)
original_f = len(obj.data.polygons)

print("Original vertices:", original_v)
print("Original faces:", original_f)

# Quadric Collapse Decimation
bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
bpy.context.view_layer.objects.active = obj

modifier = obj.modifiers.new(
    name="High_Precision_QEM",
    type='DECIMATE'
)

modifier.decimate_type = 'COLLAPSE'
modifier.ratio = ratio
modifier.use_collapse_triangulate = False

bpy.ops.object.modifier_apply(
    modifier=modifier.name
)

final_v = len(obj.data.vertices)
final_f = len(obj.data.polygons)

print("Final vertices:", final_v)
print("Final faces:", final_f)
print("Vertex retention:",
      round(final_v / original_v * 100, 2), "%")

# Export STL
if hasattr(bpy.ops.wm, "stl_export"):
    bpy.ops.wm.stl_export(
        filepath=output_file,
        export_selected_objects=True
    )
else:
    bpy.ops.export_mesh.stl(
        filepath=output_file,
        use_selection=True
    )

print("OUTPUT:", output_file)
print("PROCESS COMPLETED")
'''

# ======================================
# RUN BLENDER IN BACKGROUND
# ======================================

with tempfile.TemporaryDirectory() as temp:
    script_path = os.path.join(temp, "process.py")
    log_path = os.path.join(temp, "blender_log.txt")

    with open(script_path, "w", encoding="utf-8") as f:
        f.write(blender_script)

    command = [
        blender,
        "--background",
        "--python", script_path,
        "--",
        input_file,
        output_file,
        str(RATIO)
    ]

    with open(log_path, "w", encoding="utf-8") as log:
        process = subprocess.run(
            command,
            stdout=log,
            stderr=subprocess.STDOUT
        )

    with open(log_path, "r", encoding="utf-8") as f:
        result = f.read()

    print(result)

    if process.returncode == 0 and os.path.exists(output_file):
        messagebox.showinfo(
            "Completed",
            "Mesh reduction completed!\n\n"
            "Output:\n" + output_file
        )
    else:
        messagebox.showerror(
            "Error",
            "Processing failed.\nCheck Blender log."
        )
