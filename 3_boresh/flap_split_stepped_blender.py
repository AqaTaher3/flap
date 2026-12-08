
import os
import trimesh
import numpy as np
from shapely.geometry import Polygon

# ==========================================
# FLAP SPLITTER - STANDALONE PYTHON
# ==========================================

# -------- FILE SETTINGS --------

INPUT_STL = r"C:\Users\A\Desktop\flap\bi_soorakh.stl"
OUTPUT_DIR = r"C:\Users\A\Desktop\flap\Split_Output"

# AUTO: automatic division into three parts
# MANUAL: user-defined cut coordinates

CUT_MODE = "AUTO"

CUT_1_X_MM = 160.0
CUT_2_X_MM = 330.0

# -------- STEPPED JOINT SETTINGS --------

STEP_BANDS = 3

# Maximum offset from nominal cutting plane
STEP_OFFSET_MM = 1.5

# -------- GEOMETRY SETTINGS --------

BOOLEAN_ENGINE = "manifold"

# ==========================================


def load_mesh(path):

    if not os.path.isfile(path):
        raise FileNotFoundError(
            f"STL file not found: {path}"
        )

    mesh = trimesh.load(
        path,
        force="mesh",
        process=True
    )

    if not isinstance(mesh, trimesh.Trimesh):
        raise RuntimeError("Could not load a valid mesh.")

    if len(mesh.faces) == 0:
        raise RuntimeError("Mesh contains no faces.")

    print("\n========== INPUT ==========")
    print("Vertices:", len(mesh.vertices))
    print("Faces:", len(mesh.faces))
    print("Watertight:", mesh.is_watertight)
    print("Bounds:", mesh.bounds)

    if not mesh.is_watertight:
        raise RuntimeError(
            "Mesh is not watertight. "
            "Repair the scan before Boolean splitting."
        )

    return mesh


def create_step_profile(
    base_x,
    ymin,
    ymax,
    bands,
    offset
):

    if bands < 1:
        raise ValueError("STEP_BANDS must be >= 1")

    band_height = (ymax - ymin) / bands

    current_x = base_x + offset

    points = [(current_x, ymin)]

    for i in range(bands):

        next_y = ymin + (i + 1) * band_height

        points.append((current_x, next_y))

        if i < bands - 1:

            next_x = (
                base_x - offset
                if i % 2 == 0
                else base_x + offset
            )

            points.append((next_x, next_y))

            current_x = next_x

    return points


def create_cutter(
    base_x,
    side,
    bounds
):

    xmin, ymin, zmin = bounds[0]
    xmax, ymax, zmax = bounds[1]

    margin = max(
        xmax - xmin,
        ymax - ymin,
        zmax - zmin,
        100.0
    ) * 2.0

    xlo = xmin - margin
    xhi = xmax + margin

    ylo = ymin - margin
    yhi = ymax + margin

    zlo = zmin - margin
    zhi = zmax + margin

    profile = create_step_profile(
        base_x,
        ylo,
        yhi,
        STEP_BANDS,
        STEP_OFFSET_MM
    )

    if side == "LEFT":

        polygon_points = [
            (xlo, ylo),
            profile[0]
        ]

        polygon_points.extend(profile[1:])

        polygon_points.append((xlo, yhi))

    elif side == "RIGHT":

        polygon_points = [
            profile[0],
            (xhi, ylo),
            (xhi, yhi),
            profile[-1]
        ]

        polygon_points.extend(
            reversed(profile[:-1])
        )

    else:
        raise ValueError("Invalid cutter side.")

    polygon = Polygon(polygon_points)

    if not polygon.is_valid:
        polygon = polygon.buffer(0)

    if polygon.is_empty or polygon.geom_type != "Polygon":
        raise RuntimeError("Invalid cutter polygon.")

    cutter = trimesh.creation.extrude_polygon(
        polygon,
        height=zhi - zlo,
        engine="earcut"
    )

    cutter.apply_translation([0, 0, zlo])

    return cutter


def boolean_cut(mesh, cutter, label):

    print(f"\nProcessing {label}...")

    result = trimesh.boolean.intersection(
        [mesh, cutter],
        engine=BOOLEAN_ENGINE
    )

    if result is None:
        raise RuntimeError(
            f"Boolean intersection failed: {label}"
        )

    if isinstance(result, trimesh.Scene):
        result = trimesh.util.concatenate(
            tuple(result.geometry.values())
        )

    if len(result.faces) == 0:
        raise RuntimeError(
            f"Empty result: {label}"
        )

    if not result.is_watertight:
        raise RuntimeError(
            f"Output is not watertight: {label}"
        )

    print("Faces:", len(result.faces))

    return result


def export_part(mesh, filename):

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True
    )

    path = os.path.join(
        OUTPUT_DIR,
        filename
    )

    mesh.export(path, file_type="stl")

    print("Saved:", path)


def main():

    print("\n================================")
    print("       FLAP SPLITTER")
    print("================================")

    original = load_mesh(INPUT_STL)

    bounds = original.bounds

    xmin = bounds[0][0]
    xmax = bounds[1][0]

    x_length = xmax - xmin

    if CUT_MODE.upper() == "AUTO":

        cut1 = xmin + x_length / 3.0
        cut2 = xmin + 2.0 * x_length / 3.0

    elif CUT_MODE.upper() == "MANUAL":

        cut1 = CUT_1_X_MM
        cut2 = CUT_2_X_MM

    else:

        raise ValueError(
            "CUT_MODE must be AUTO or MANUAL."
        )

    if not xmin < cut1 < cut2 < xmax:

        raise ValueError(
            "Invalid cutting positions."
        )

    print("\n========== CUT POSITIONS ==========")

    print("Cut 1:", cut1)
    print("Cut 2:", cut2)

    # ==================================
    # PART 1
    # ==================================

    cutter_1_left = create_cutter(
        cut1,
        "LEFT",
        bounds
    )

    part1 = boolean_cut(
        original.copy(),
        cutter_1_left,
        "PART 1"
    )

    # ==================================
    # PART 2
    # ==================================

    cutter_1_right = create_cutter(
        cut1,
        "RIGHT",
        bounds
    )

    part2 = boolean_cut(
        original.copy(),
        cutter_1_right,
        "PART 2 - FIRST CUT"
    )

    cutter_2_left = create_cutter(
        cut2,
        "LEFT",
        bounds
    )

    part2 = boolean_cut(
        part2,
        cutter_2_left,
        "PART 2 - SECOND CUT"
    )

    # ==================================
    # PART 3
    # ==================================

    cutter_2_right = create_cutter(
        cut2,
        "RIGHT",
        bounds
    )

    part3 = boolean_cut(
        original.copy(),
        cutter_2_right,
        "PART 3"
    )

    # ==================================
    # EXPORT
    # ==================================

    export_part(
        part1,
        "flap_part_1.stl"
    )

    export_part(
        part2,
        "flap_part_2.stl"
    )

    export_part(
        part3,
        "flap_part_3.stl"
    )

    print("\n================================")
    print("       SPLITTING COMPLETE")
    print("================================")

    print("Part 1:", len(part1.faces))
    print("Part 2:", len(part2.faces))
    print("Part 3:", len(part3.faces))

    print("\nOutput:", OUTPUT_DIR)


if __name__ == "__main__":

    main()
