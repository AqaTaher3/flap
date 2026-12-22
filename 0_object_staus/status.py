import numpy as np
import trimesh
from collections import defaultdict

def load(path):
    m = trimesh.load(path, force='mesh', process=True)
    if not len(m.faces) or not np.isfinite(m.vertices).all():
        raise ValueError('Empty or invalid mesh')
    return m

def boundaries(m):
    counts = np.bincount(m.edges_unique_inverse, minlength=len(m.edges_unique))
    edges = m.edges_unique[counts == 1]
    graph = defaultdict(set)
    for a,b in edges:
        graph[int(a)].add(int(b)); graph[int(b)].add(int(a))
    unseen = set(graph); loops=[]; irregular=0
    while unseen:
        start=min(unseen); stack=[start]; group=set()
        while stack:
            a=stack.pop()
            if a in group: continue
            group.add(a); stack.extend(graph[a]-group)
        unseen-=group
        if any(len(graph[a])!=2 for a in group):
            irregular+=1; continue
        seq=[start]; prev=None; cur=start
        while True:
            nxt=min(graph[cur]-({prev} if prev is not None else set()))
            if nxt==start: break
            seq.append(nxt); prev,cur=cur,nxt
        p=m.vertices[seq]; center=p.mean(axis=0); _,_,basis=np.linalg.svd(p-center,full_matrices=False)
        perimeter=float(np.linalg.norm(p-np.roll(p,1,axis=0),axis=1).sum())
        xy=(p-center)@basis[:2].T
        area=abs(float(np.sum(xy[:,0]*np.roll(xy[:,1],-1)-xy[:,1]*np.roll(xy[:,0],-1))/2))
        loops.append(dict(ids=seq,center=center.tolist(),size=np.ptp(p,axis=0).tolist(),perimeter=perimeter,area=area,planarity=float(np.max(np.abs((p-center)@basis[-1]))),circularity=4*np.pi*area/max(perimeter**2,1e-30)))
    return counts,loops,irregular

def analyze(m):
    counts,loops,irregular=boundaries(m)
    return {'vertices':len(m.vertices),'faces':len(m.faces),'edges':len(counts),'dimensions':m.extents.tolist(),'area':float(m.area),'volume':float(m.volume) if m.is_volume else None,'watertight':bool(m.is_watertight),'winding':bool(m.is_winding_consistent),'euler':int(m.euler_number),'boundary_edges':int((counts==1).sum()),'nonmanifold_edges':int((counts>2).sum()),'components':len(trimesh.graph.connected_components(m.face_adjacency,nodes=np.arange(len(m.faces)))),'duplicate_faces':int((~m.unique_faces()).sum()),'degenerate_faces':int((~m.nondegenerate_faces()).sum()),'irregular_boundaries':irregular,'holes':[{k:v for k,v in h.items() if k!='ids'} for h in loops]}
