import trimesh
from collections import Counter
import numpy as np



path = r"C:\Users\A\Videos\Projects\kham flap mortezi\flapmortezi3 - Copy_10pct.stl"
mesh = trimesh.load(path, force="mesh", process=True)

print("Faces:", len(mesh.faces))
print("Vertices:", len(mesh.vertices))
print("Watertight:", mesh.is_watertight)
print("Winding consistent:", mesh.is_winding_consistent)
print("Euler number:", mesh.euler_number)

# شمارش لبه‌های باز
edges = np.sort(mesh.edges, axis=1)
unique_edges, counts = np.unique(
    edges, axis=0, return_counts=True
)

boundary = np.sum(counts == 1)
non_manifold = np.sum(counts > 2)

print("Boundary edges:", boundary)
print("Non-manifold edges:", non_manifold)

# تعداد اجزای جداگانه، بدون اجرای fill_holes
components = trimesh.graph.connected_components(
    mesh.face_adjacency,
    min_len=1
)

print("Connected components:", len(components))



# پارامتر	مقدار	تحلیل
# Faces	4,999,114	بسیار سنگین
# Vertices	2,500,130	تعداد رأس زیاد
# Watertight	False	مش کاملاً بسته نیست
# Winding consistent	True	جهت سطوح سازگار است
# Euler number	-156	توپولوژی پیچیده
# Boundary edges	1,458	لبه‌های باز وجود دارد
# Non-manifold edges	0	بسیار خوب
# Connected components	1	کل مدل یکپارچه است