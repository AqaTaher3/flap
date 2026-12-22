"""Half-lap cutters in millimetres. Local Z is the through direction."""
import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from scipy.optimize import differential_evolution


def layout(mesh, width, spec):
    axis = spec['axis']
    u, v, w = np.roll(np.eye(3), 1-axis, axis=0)
    t = np.radians(spec['angle'])
    frame = np.column_stack((u*np.cos(t)+w*np.sin(t), v, w*np.cos(t)-u*np.sin(t)))
    bounds = trimesh.bounds.corners(mesh.bounds) @ frame
    x,y,z = bounds.min(0)
    right,top,back = bounds.max(0)
    lines = []
    for i in range(2):
        if spec.get('points') is None:
            a = b = x+(i+1)*(right-x)/3
        else:
            (a,start,_),(b,end,_) = np.asarray(spec['points'][i]) @ frame
            if abs(end-start)<1e-6:
                raise ValueError('Separate endpoints along Travel')
            slope = (b-a)/(end-start)
            a,b = a+slope*(y-start), a+slope*(top-start)
        half = width/2*np.hypot(1,(b-a)/(top-y))
        lines.append(np.array([[a-half,y],[b-half,top],[a+half,y],[b+half,top]]))
    if width<=0 or np.any(lines[0][2:,0]>=lines[1][:2,0]):
        raise ValueError('Keep both overlap strips separate and cut 1 before cut 2')
    return lines,frame,x,z,back


def sampler(mesh):
    from vtkmodules.vtkCommonCore import vtkPoints,vtkIdList
    from vtkmodules.vtkCommonDataModel import vtkStaticCellLocator
    from studio import surface
    locator=vtkStaticCellLocator()
    locator.SetDataSet(surface(mesh.vertices,mesh.faces))
    locator.BuildLocator()
    points=vtkPoints()
    points.SetDataTypeToDouble()
    ids=vtkIdList()

    def sample(a,b,normal):
        points.Reset()
        ids.Reset()
        locator.IntersectWithLine(a,b,1e-8,points,ids)
        if not points.GetNumberOfPoints():
            return np.nan
        hits=sorted(np.dot(points.GetPoint(i),normal) for i in range(points.GetNumberOfPoints()))
        hits=[hits[0]]+[v for u,v in zip(hits,hits[1:]) if v-u>1e-5]
        if len(hits)>2:
            raise ValueError('Multiple walls in overlap. Move the cut or change tilt.')
        return sum(hits)/2 if len(hits)==2 else np.nan
    return sample


def cutter(line,frame,x,z,back,sample,step):
    import mapbox_earcut
    rows=max(3,int(np.ceil(np.linalg.norm(line[1]-line[0])/step))+1)
    cols=max(3,int(np.ceil((line[2,0]-line[0,0])/step))+1)
    if rows*cols>500000:
        raise ValueError('Overlap grid too large. Check units or cut direction.')
    grid=np.linspace(line[0],line[1],rows)
    xs=grid[:,0,None]+np.linspace(0,line[2,0]-line[0,0],cols)
    ys=grid[:,1].copy()
    ys[0]+=1e-5
    ys[-1]-=1e-5
    low,high=z-1,back+1
    mid=np.array([[sample(frame@[u,v,low],frame@[u,v,high],frame[:,2])
                   for u in row] for row,v in zip(xs,ys)])
    missing=np.isnan(mid)
    if not np.any(~missing.any(axis=1)):
        raise ValueError('No continuous wall across overlap. Check thickness direction.')
    mid=mid[tuple(distance_transform_edt(missing,return_distances=False,return_indices=True))]
    rings=[]
    left=min(x,xs.min())-2
    for i,(row,v,h) in enumerate(zip(xs,ys,mid)):
        if i==0:
            v-=1
        elif i==rows-1:
            v+=1
        rings.append([[left,v,high],[row[0],v,high],
                      *[[a,v,b] for a,b in zip(row,h)],
                      [row[-1],v,low],[left,v,low]])
    n=cols+4
    a=np.arange((rows-1)*n)
    b=np.where(a%n==n-1,a-n+1,a+1)
    faces=[np.column_stack((a,b,a+n)),np.column_stack((b,b+n,a+n))]
    for i in (0,rows-1):
        cap=np.array(rings[i])[:,[0,2]]
        triangles=mapbox_earcut.triangulate_float64(cap,np.array([n],dtype=np.uint32))
        faces.append((triangles if i==0 else triangles[::-1]).reshape(-1,3)+i*n)
    tool=trimesh.Trimesh(np.vstack(rings)@frame.T,np.vstack(faces),process=False)
    tool.fix_normals()
    if not tool.is_volume:
        raise ValueError('Invalid overlap surface')
    return tool


def split_lap(mesh,width,spec):
    lines,frame,x,z,back=layout(mesh,width,spec)
    sample=sampler(mesh)
    rest=mesh
    for line in lines:
        tool=cutter(line,frame,x,z,back,sample,spec.get('pitch',1.0))
        yield rest.intersection(tool,engine='manifold')
        rest=rest.difference(tool,engine='manifold')
    yield rest


def printer_pose(mesh):
    vertices=np.asarray(mesh.vertices)
    rotation=np.eye(3)
    if max(mesh.extents)>350:
        hull=vertices[ConvexHull(vertices).vertices]
        # Search on support points, then verify every vertex.
        dirs=Rotation.random(512,random_state=42).as_matrix()[:,0]
        support=np.unique(np.concatenate([(hull@d.T).argmax(0) for d in np.array_split(dirs,32)]))
        def score(angles):
            return np.ptp(hull[support]@Rotation.from_euler('xyz',angles).as_matrix().T,axis=0).max()
        result=differential_evolution(score,[(-np.pi,np.pi)]*3,seed=42,maxiter=85,tol=.0001)
        rotation=Rotation.from_euler('xyz',result.x).as_matrix()
    points=vertices@rotation.T
    size=np.ptp(points,axis=0)
    transform=np.eye(4)
    transform[:3,:3]=rotation
    transform[:3,3]=-points.min(0)
    return dict(fits_350=bool(max(size)<=350),size_mm=size.tolist(),transform=transform.tolist())
