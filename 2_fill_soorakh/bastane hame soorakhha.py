
import trimesh
import numpy as np

input_file = r"C:\Users\A\Desktop\flap\filled.stl"
output_file = r"C:\Users\A\Desktop\flap\bi_soorakh.stl"

mesh = trimesh.load(input_file, force="mesh")

edges = np.sort(mesh.edges, axis=1)
unique, counts = np.unique(
    edges, axis=0, return_counts=True
)

boundary = unique[counts == 1]

if len(boundary) != 3:
    raise RuntimeError(
        f"Expected 3 boundary edges, found {len(boundary)}"
    )

# سه رأس حلقه باز
vertices = np.unique(boundary)

if len(vertices) != 3:
    raise RuntimeError("Boundary is not a triangular loop")

# ایجاد Face جدید
new_face = vertices.reshape(1, 3)

# ساخت مش جدید
new_faces = np.vstack([mesh.faces, new_face])

fixed = trimesh.Trimesh(
    vertices=mesh.vertices.copy(),
    faces=new_faces,
    process=True
)

print("Watertight:", fixed.is_watertight)
print("Winding consistent:", fixed.is_winding_consistent)
print("Faces:", len(fixed.faces))

if fixed.is_watertight and fixed.is_winding_consistent:
    fixed.export(output_file)
    print("Saved:", output_file)
else:
    print("Not exported: topology needs further inspection")
