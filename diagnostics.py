import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

log = logging.getLogger('flap')
LOG_PATH = Path(__file__).resolve().parent / 'logs' / 'flap.log'


def configure(path=LOG_PATH):
    log.setLevel(logging.INFO)
    log.propagate = False
    fmt = logging.Formatter('%(asctime)s %(levelname)s %(threadName)s | %(message)s')
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    log.addHandler(console)
    try:
        path.parent.mkdir(exist_ok=True, parents=True)
        file = RotatingFileHandler(path, maxBytes=3000000, backupCount=3, encoding='utf8')
        file.setFormatter(fmt)
        log.addHandler(file)
    except OSError:
        log.exception('Cannot create log %s. Console only.', path)
    else:
        log.info('FLAP started | Python %s | Log %s', sys.executable, path)

    def uncaught(kind, value, tb):
        if issubclass(kind, KeyboardInterrupt):
            return sys.__excepthook__(kind, value, tb)
        log.error('Unhandled exception', exc_info=(kind, value, tb))
    sys.excepthook = uncaught


def topology_error(mesh, info):
    import numpy as np
    counts = np.bincount(mesh.edges_unique_inverse)
    bad = mesh.edges_unique[counts > 2]
    boundary = mesh.edges_unique[counts == 1]
    degree = np.bincount(boundary.ravel())
    branches = np.flatnonzero((degree > 0) & (degree != 2))
    for edge in bad[:10]:
        log.error('Non-manifold edge %s | endpoints XYZ mm %s',
                  edge.tolist(), mesh.vertices[edge].round(5).tolist())
    for vertex in branches[:10]:
        log.error('Boundary vertex %d | degree %d | XYZ mm %s',
                  vertex, degree[vertex], mesh.vertices[vertex].round(5).tolist())
    return (f"Cannot fill safely. Non-manifold edges: {info['nonmanifold_edges']}, "
            f"irregular boundary groups: {info['irregular_boundaries']}. "
            "Repair the mesh before filling. See log for sample coordinates.")
