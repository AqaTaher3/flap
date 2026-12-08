import os
# مسیر فایل ورودی
input_file = r"C:\Users\A\Desktop\flap\10pcpt.stl"

# مسیر فایل خروجی
output_file = r"C:\Users\A\Desktop\flap\filled.stl"

# بارگذاری مش
ms = pymeshlab.MeshSet()
ms.load_new_mesh(input_file)

print("Mesh loaded successfully")

# بستن سوراخ‌ها
ms.apply_filter(
    'meshing_close_holes',
    maxholesize=2000
)

print("Holes repaired")

# ذخیره خروجی
ms.save_current_mesh(output_file)

print("Saved:", output_file)
