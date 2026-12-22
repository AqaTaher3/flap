import importlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import numpy as np
import trimesh
from shapely.geometry import Polygon

status = importlib.import_module('0_object_staus.status')
repair = importlib.import_module('2_fill_soorakh.fill').repair
reduce_mesh = importlib.import_module('1_reduce_mesh.Mesh_Reducer').reduce_mesh


def validate(mesh):
    if not mesh.is_volume or mesh.body_count != 1:
        raise ValueError('Expected one closed solid. Check scan defects or cut positions.')


def split(mesh, offset, bands, cuts=None):
    (x, y, z), (_, top, _) = mesh.bounds
    width, height, depth = mesh.extents
    if offset <= 0 or bands < 2:
        raise ValueError('Use positive offset and at least two bands')
    steps = (-1.)**np.arange(bands) * offset
    if cuts is None:
        paths = x + width * np.array([[1.], [2.]]) / 3 + steps
    else:
        if bands < 3 or np.shape(cuts) != (2, 2):
            raise ValueError('Manual mode requires two endpoint pairs and at least three bands')
        paths = np.array([np.linspace(a,b,bands) for a,b in cuts])
        paths[:,1:-1] += steps[1:-1] - offset
    left,right = paths
    if not np.all((x < left) & (left < right) & (right < x + width)):
        raise ValueError('Keep both stepped cuts inside X bounds with cut 1 before cut 2')
    if np.any(np.maximum(left[:-1],left[1:]) >= np.minimum(right[:-1],right[1:])):
        raise ValueError('Cut steps intersect. Increase spacing or reduce offset.')
    pad = max(mesh.extents)
    rest = mesh
    for path in paths:
        levels = np.linspace(y, top, bands + 1)
        levels[0] -= pad
        levels[-1] += pad
        profile = [(x - pad, levels[0])]
        for i in range(bands):
            u = path[i]
            profile.extend([(u, levels[i]), (u, levels[i+1])])
        profile.append((x - pad, levels[-1]))
        tool = trimesh.creation.extrude_polygon(Polygon(profile), depth + 2*pad, engine='earcut')
        tool.apply_translation([0, 0, z - pad])
        yield rest.intersection(tool, engine='manifold')
        rest = rest.difference(tool, engine='manifold')
    yield rest


def process(source, folder, target, tolerance, offset, bands, cuts=None):
    mesh = source.copy()
    mesh.update_faces(mesh.unique_faces() & mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    mesh.fix_normals()
    info = status.analyze(mesh)
    if info['irregular_boundaries'] or info['nonmanifold_edges']:
        raise ValueError('Resolve irregular or non-manifold edges before filling')
    count = len(info['holes'])
    if count:
        mesh, _ = repair(mesh, range(count))
        mesh.fix_normals()
    validate(mesh)
    attempts = []
    reduction = {'faces_before': len(mesh.faces), 'faces_after': len(mesh.faces)}
    for _ in range(5):
        if target >= len(mesh.faces):
            break
        try:
            candidate, result = reduce_mesh(mesh, target, tolerance)
            validate(candidate)
            mesh, reduction = candidate, result
            break
        except ValueError as error:
            attempts.append(str(error))
            target = (target + len(mesh.faces) + 1) // 2

    report = status.analyze(mesh)
    dest = Path(folder) / ('FLAP_' + uuid4().hex[:10])
    report.update(output=str(dest), manual_x_mm=cuts, holes_filled=count, reduction=reduction,
                  rejected_attempts=attempts, offset_mm=offset, bands=bands, parts=[])
    with TemporaryDirectory(dir=folder) as tmp:
        for i, part in enumerate(split(mesh, offset, bands, cuts), 1):
            path = Path(tmp) / f'flap_part_{i}.stl'
            part.export(path)
            saved = status.load(path)
            validate(saved)
            report['parts'].append(dict(file=path.name, faces=len(saved.faces), volume=float(saved.volume)))
        total = sum(p['volume'] for p in report['parts'])
        if not np.isclose(total, mesh.volume, rtol=1e-5, atol=0):
            raise ValueError('Volume mismatch after cutting')
        (Path(tmp)/'report.json').write_text(json.dumps(report, indent=2))
        Path(tmp).rename(dest)
    return mesh, report

