
import trimesh
import numpy as np

file = r"C:\Users\A\Desktop\flap\filled.stl"
mesh = trimesh.load(file, force="mesh")

edges = np.sort(mesh.edges, axis=1)
unique, counts = np.unique(
    edges, axis=0, return_counts=True
)

boundary = unique[counts == 1]

print("Remaining boundary edges:", len(boundary))

for i, edge in enumerate(boundary):
    p1, p2 = mesh.vertices[edge]

    print(f"\nEdge {i+1}")
    print("Point 1:", p1)
    print("Point 2:", p2)
    print("Length:", np.linalg.norm(p1-p2))
