import trimesh
from lap import split_lap,printer_pose
spec=dict(lap=True,points=None,axis=1,angle=0)
box=trimesh.creation.box([500,400,4])
parts=list(split_lap(box,10,spec))
for p in parts:
    print(p.is_volume,p.extents,p.volume,printer_pose(p)['size_mm'])
import numpy as np
from tempfile import TemporaryDirectory
from pathlib import Path
from pipeline import process
assert all(p.is_volume for p in parts)
assert np.isclose(sum(p.volume for p in parts),box.volume)
for i in range(2):
    center=500*((i+1)/3-.5)
    for z,index in [(-1,i),(1,i+1)]:
        probe=trimesh.creation.box([1,1,.5])
        probe.apply_translation([center,0,z])
        assert np.isclose(parts[index].intersection(probe,engine='manifold').volume,.5)

# Curved 4 mm wall
from shapely.geometry import Polygon
y=np.linspace(-60,60,61)
z=y**2/300
section=Polygon(list(zip(y,z))+list(zip(y[::-1],z[::-1]+4)))
shell=trimesh.creation.extrude_polygon(section,150,engine='earcut')
shell.vertices=np.roll(shell.vertices,1,axis=1)
with TemporaryDirectory() as tmp:
    _,report=process(shell,tmp,100000,.1,10,3,spec)
    assert len(list(Path(report['output']).glob('K2_*.stl')))==3
    print('Curved STL export OK')
