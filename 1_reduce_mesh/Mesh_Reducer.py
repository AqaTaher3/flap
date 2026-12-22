import numpy as np
import trimesh
import importlib
status=importlib.import_module('0_object_staus.status')

def reduce_mesh(mesh,target,tolerance,samples=20000):
    import pymeshlab as ml
    import open3d as o3d
    if not 4<=target<len(mesh.faces) or tolerance<=0: raise ValueError('Invalid target or tolerance')
    def distance(a,b):
        scene=o3d.t.geometry.RaycastingScene()
        scene.add_triangles(o3d.core.Tensor(np.asarray(b.vertices,dtype=np.float32)),o3d.core.Tensor(np.asarray(b.faces,dtype=np.uint32)))
        pts,_=trimesh.sample.sample_surface(a,samples,seed=42)
        d=scene.compute_distance(o3d.core.Tensor(pts.astype(np.float32))).numpy()
        return float(d.max()),float(np.sqrt(np.mean(d*d)))
    base=status.analyze(mesh)
    ms=ml.MeshSet(); ms.add_mesh(ml.Mesh(vertex_matrix=mesh.vertices,face_matrix=mesh.faces))
    ms.apply_filter('meshing_decimation_quadric_edge_collapse',targetfacenum=int(target),preserveboundary=True,boundaryweight=10.0,preservenormal=True,preservetopology=True,optimalplacement=True,qualitythr=0.5,planarquadric=True,autoclean=False)
    out=ms.current_mesh(); candidate=trimesh.Trimesh(vertices=out.vertex_matrix(),faces=out.face_matrix(),process=False)
    after=status.analyze(candidate)
    for k in ('watertight','winding','euler','components','irregular_boundaries','nonmanifold_edges'):
        if base[k]!=after[k]: raise ValueError(f'Topology changed: {k}; use a higher target')
    if len(base['holes'])!=len(after['holes']): raise ValueError('Boundary loop count changed')
    a,b=distance(mesh,candidate),distance(candidate,mesh)
    report={'faces_before':len(mesh.faces),'faces_after':len(candidate.faces),'sampled_max_error':max(a[0],b[0]),'sampled_rms_error':max(a[1],b[1])}
    if report['sampled_max_error']>tolerance: raise ValueError(f'Error exceeds tolerance: {report}; increase target')
    return candidate,report
