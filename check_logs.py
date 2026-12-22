import io
import logging
import sys
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import trimesh
from diagnostics import configure
from main import Worker
from pipeline import process

if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'flap.log'
        console=io.StringIO()
        previous=sys.excepthook
        with redirect_stdout(console):
            configure(path)
            mesh=trimesh.Trimesh([[0,0,0],[1,0,0],[0,1,0],[0,-1,0],[0,0,1]],
                                 [[0,1,2],[1,0,3],[0,1,4]],process=False)
            worker=Worker(lambda:process(mesh,tmp,100,.1,10,3))
            worker.setObjectName('Full export')
            worker.start()
            assert worker.wait(15000)
            logging.shutdown()
            sys.excepthook=previous
        print(console.getvalue())
        for output in [console.getvalue(),path.read_text(encoding='utf8')]:
            for marker in ['Traceback','Non-manifold edges: 1','endpoints XYZ mm','Failed | Full export']:
                assert marker in output,marker
