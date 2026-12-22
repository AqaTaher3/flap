from pipeline import process
import trimesh
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    box = trimesh.creation.box([60,30,10])
    box.update_faces(box.face_normals[:,2] < .9)
    _, r = process(box, folder, 100, .1, 1.5, 3)
    assert r['holes_filled']==1 and len(r['parts'])==3
    assert abs(r['parts'][0]['volume']-6150)<.01
    _, r = process(box, folder, 100, .1, 1.5, 3, ((-16,-12),(6,14)))
    assert [round(p['volume']) for p in r['parts']] == [4500,7200,6300]
    try:
        process(box, folder, 100, .1, 1.5, 3, ((-10,12),(10,5)))
    except ValueError as exc:
        assert 'cut 1' in str(exc)
    else:
        raise AssertionError('Crossing cuts accepted')
    sphere = trimesh.creation.icosphere(radius=20)
    _, r = process(sphere, folder, 640, .5, 1, 3)
    print(r['reduction'],r['rejected_attempts'])
    assert r['faces'] < len(sphere.faces)
    assert r['reduction']['sampled_max_error'] <= .5

