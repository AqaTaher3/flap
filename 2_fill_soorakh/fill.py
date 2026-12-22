import numpy as np
import trimesh
import importlib
from shapely.geometry import Polygon
status=importlib.import_module('0_object_staus.status')

def repair(mesh,selected,max_planarity=0.1):
    _,loops,_=status.boundaries(mesh)
    additions=[]
    for i in sorted(set(selected)):
        h=loops[i]; ids=np.array(h['ids']); p=mesh.vertices[ids]
        if h['planarity']>max_planarity: raise ValueError(f'Hole {i+1}: nonplanar; manual reconstruction required')
        _,_,basis=np.linalg.svd(p-p.mean(axis=0),full_matrices=False)
        xy=(p-p.mean(axis=0))@basis[:2].T; poly=Polygon(xy)
        if not poly.is_valid or poly.area<=0: raise ValueError(f'Hole {i+1}: invalid polygon')
        v,f=trimesh.creation.triangulate_polygon(poly,engine='earcut')
        mapping=[]
        for q in v:
            d=np.linalg.norm(xy-q,axis=1); j=int(d.argmin())
            if d[j]>1e-8: raise ValueError('Unexpected new vertex')
            mapping.append(ids[j])
        faces=np.array(mapping)[f]; a,b=ids[:2]
        old=mesh.faces[np.any(mesh.faces==a,axis=1)&np.any(mesh.faces==b,axis=1)]
        if len(old)!=1: raise ValueError('Invalid boundary')
        def direction(tris):
            for t in tris:
                for x,y in zip(t,np.roll(t,-1)):
                    if x==a and y==b:return 1
                    if x==b and y==a:return -1
            raise ValueError('Missing edge')
        if direction(old)==direction(faces): faces=faces[:,::-1]
        additions.extend(faces)
    if not additions: raise ValueError('Select at least one hole')
    result=trimesh.Trimesh(vertices=mesh.vertices.copy(),faces=np.vstack([mesh.faces,additions]),process=False)
    before=status.analyze(mesh); after=status.analyze(result)
    if after['nonmanifold_edges']!=before['nonmanifold_edges'] or (before['winding'] and not after['winding']) or len(after['holes'])!=len(loops)-len(set(selected)) or after['boundary_edges']!=before['boundary_edges']-sum(len(loops[i]['ids']) for i in set(selected)):
        raise ValueError('Repair validation failed')
    return result,after
