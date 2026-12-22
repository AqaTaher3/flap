from diagnostics import log, topology_error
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


def profiles(mesh, offset, bands, cuts):
    from shapely.geometry import LineString
    frame = np.eye(3)
    xyz = isinstance(cuts, dict)
    if xyz:
        axis = cuts['axis']
        u,v,w = np.roll(np.eye(3), 1-axis, axis=0)
        t = np.radians(cuts['angle'])
        frame = np.column_stack((u*np.cos(t)+w*np.sin(t), v, w*np.cos(t)-u*np.sin(t)))
    corners = trimesh.bounds.corners(mesh.bounds) @ frame
    x,y,z = corners.min(0)
    right,top,back = corners.max(0)
    pad = np.linalg.norm(mesh.extents)
    if offset <= 0 or bands < (2 if cuts is None else 3):
        raise ValueError('Check offset and band count')
    steps = (-1.)**np.arange(bands)*offset
    paths = []
    for k in range(2):
        start,end = y,top
        if cuts is None:
            values = x+(right-x)*(k+1)/3+steps
        else:
            if xyz:
                (a,start,_),(b,end,_) = np.asarray(cuts['points'][k]) @ frame
                if abs(end-start) < pad*1e-7:
                    raise ValueError('Separate endpoints along the selected travel axis')
                if start>end:
                    start,end,a,b=end,start,b,a
            else:
                a,b=cuts[k]
            values=np.linspace(a,b,bands)
            values[1:-1]+=steps[1:-1]-offset
        if min(values)<=x or max(values)>=right:
            raise ValueError('Steps outside model bounds. Adjust points or offset.')
        levels=np.linspace(start,end,bands+1)
        levels[0],levels[-1]=y,top
        if np.any(np.diff(levels)<=0):
            raise ValueError('Choose endpoints within the model')
        paths.append(np.column_stack((np.repeat(values,2),np.repeat(levels,2)[1:-1])))
    if paths[0][0,0]>=paths[1][0,0] or LineString(paths[0]).intersects(LineString(paths[1])):
        raise ValueError('Keep cut 1 before cut 2 without crossing or touching')
    return paths,frame,x,z,back,pad


def split(mesh, offset, bands, cuts=None):
    if isinstance(cuts,dict) and cuts.get('lap'):
        from lap import split_lap
        yield from split_lap(mesh,offset,cuts)
        return
    paths,frame,x,z,back,pad=profiles(mesh,offset,bands,cuts)
    rest=mesh
    for path in paths:
        path[0,1]-=pad
        path[-1,1]+=pad
        polygon=Polygon([(x-pad,path[0,1]),*path,(x-pad,path[-1,1])])
        tool=trimesh.creation.extrude_polygon(polygon,back-z+2*pad,engine='earcut')
        tool.apply_translation([0,0,z-pad])
        transform=np.eye(4)
        transform[:3,:3]=frame
        tool.apply_transform(transform)
        yield rest.intersection(tool,engine='manifold')
        rest=rest.difference(tool,engine='manifold')
    yield rest


def process(source, folder, target, tolerance, offset, bands, cuts=None):
    log.info('Cleanup | faces=%d target=%d tolerance=%s offset=%s cuts=%s',len(source.faces),target,tolerance,offset,cuts)
    mesh = source.copy()
    mesh.update_faces(mesh.unique_faces() & mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    mesh.fix_normals()
    info = status.analyze(mesh)
    log.info('After cleanup | %s', {**info,'holes':len(info['holes'])})
    if info['irregular_boundaries'] or info['nonmanifold_edges']:
        raise ValueError(topology_error(mesh,info))
    count = len(info['holes'])
    if count:
        log.info('Filling %d holes',count)
        mesh, _ = repair(mesh, range(count))
        mesh.fix_normals()
    validate(mesh)
    attempts = []
    reduction = {'faces_before': len(mesh.faces), 'faces_after': len(mesh.faces)}
    for _ in range(5):
        if target >= len(mesh.faces):
            break
        try:
            log.info('Reducing to %d faces',target)
            candidate, result = reduce_mesh(mesh, target, tolerance)
            validate(candidate)
            mesh, reduction = candidate, result
            break
        except ValueError as error:
            log.warning('Reduction rejected | %s',error)
            attempts.append(str(error))
            target = (target + len(mesh.faces) + 1) // 2

    report = status.analyze(mesh)
    dest = Path(folder) / ('FLAP_' + uuid4().hex[:10])
    report.update(output=str(dest), manual_x_mm=cuts, holes_filled=count, reduction=reduction,
                  rejected_attempts=attempts, offset_mm=offset, bands=bands, parts=[])
    with TemporaryDirectory(dir=folder) as tmp:
        log.info('Splitting | %s',reduction)
        for i, part in enumerate(split(mesh, offset, bands, cuts), 1):
            path = Path(tmp) / f'flap_part_{i}.stl'
            log.info('Exporting part %d | faces=%d',i,len(part.faces))
            part.export(path)
            saved = status.load(path)
            validate(saved)
            if isinstance(cuts,dict) and cuts.get('lap'):
                from lap import printer_pose
                pose=printer_pose(saved)
                report.setdefault('printer',[]).append(pose)
                if pose['fits_350']:
                    printable=saved.copy().apply_transform(pose['transform'])
                    printable.export(Path(tmp)/f'K2_{i}.stl')
            report['parts'].append(dict(file=path.name, faces=len(saved.faces), volume=float(saved.volume)))
        total = sum(p['volume'] for p in report['parts'])
        if not np.isclose(total, mesh.volume, rtol=1e-5, atol=0):
            raise ValueError('Volume mismatch after cutting')
        (Path(tmp)/'report.json').write_text(json.dumps(report, indent=2))
        Path(tmp).rename(dest)
    log.info('Saved output | %s',dest)
    return mesh, report

