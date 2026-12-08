file = r"C:\Users\A\Desktop\flap\filled.stl"
import trimesh
import numpy as np


mesh = trimesh.load(file, force="mesh")

# شمارش لبه‌های مرزی
edges = np.sort(mesh.edges, axis=1)
unique_edges, counts = np.unique(
    edges, axis=0, return_counts=True
)

boundary_edges = unique_edges[counts == 1]

# شمارش لبه‌های Non-manifold
non_manifold = np.sum(counts > 2)

print("\n--- FINAL MESH REPORT ---")
print("Faces:", len(mesh.faces))
print("Vertices:", len(mesh.vertices))
print("Watertight:", mesh.is_watertight)
print("Winding consistent:", mesh.is_winding_consistent)
print("Euler number:", mesh.euler_number)
print("Boundary edges:", len(boundary_edges))
print("Non-manifold edges:", non_manifold)
print("Connected components:", len(mesh.split()))
print("Volume:", mesh.volume)
