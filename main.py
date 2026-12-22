from diagnostics import configure, log, LOG_PATH
if __name__ == '__main__':
    configure()
import sys, json, importlib
from pathlib import Path
from PySide6.QtCore import QThread, Signal, QSettings
from PySide6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QFileDialog,QLineEdit,QPlainTextEdit,QProgressBar,QSpinBox,QDoubleSpinBox,QListWidget,QListWidgetItem,QMessageBox,QAbstractItemView)
status=importlib.import_module('0_object_staus.status')
reducer=importlib.import_module('1_reduce_mesh.Mesh_Reducer')
repair=importlib.import_module('2_fill_soorakh.fill')
class Worker(QThread):
    done=Signal(object); failed=Signal(str)
    def __init__(self,fn): super().__init__(); self.fn=fn
    def run(self):
        try:
            result=self.fn()
            log.info('Completed | %s', self.objectName())
            self.done.emit(result)
        except Exception as e:
            log.exception('Failed | %s', self.objectName())
            self.failed.emit(str(e))
class Window(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle('FLAP | Mesh Workbench'); self.resize(960,720); self.setAcceptDrops(True); self.settings=QSettings('Flap','Workbench'); self.mesh=None; self.source=None; self.worker=None
        l=QVBoxLayout(self); l.addWidget(QLabel('FLAP  /  Mesh Workbench')); l.addWidget(QLabel('Drop STL / OBJ / PLY here, or browse. Coordinates assumed millimetres.'))
        row=QHBoxLayout(); self.path=QLineEdit(); self.path.setReadOnly(True); row.addWidget(self.path); self.browse=QPushButton('Browse…'); row.addWidget(self.browse); self.browse.clicked.connect(self.open); l.addLayout(row)
        row=QHBoxLayout(); self.target=QSpinBox(); self.target.setRange(4,100000000); self.target.setValue(500000); self.tol=QDoubleSpinBox(); self.tol.setDecimals(3); self.tol.setRange(.001,100); self.tol.setValue(.1); row.addWidget(QLabel('Target faces')); row.addWidget(self.target); row.addWidget(QLabel('Sampled error limit (mm)')); row.addWidget(self.tol); l.addLayout(row)
        row=QHBoxLayout(); self.reduce=QPushButton('Reduce faces'); self.fill=QPushButton('Repair selected holes'); self.save=QPushButton('Export STL…'); self.reset=QPushButton('Reload original'); self.buttons=[self.browse,self.reduce,self.fill,self.save,self.reset];
        for b in self.buttons[1:]:row.addWidget(b); b.setEnabled(False)
        l.addLayout(row); self.reduce.clicked.connect(self.optimize); self.fill.clicked.connect(self.patch); self.save.clicked.connect(self.export); self.reset.clicked.connect(lambda:self.load(self.source))
        l.addWidget(QLabel('Boundary loops — select only confirmed scan defects. Full export asks before filling all.')); self.holes=QListWidget(); self.holes.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection); l.addWidget(self.holes); self.report=QPlainTextEdit(); self.report.setReadOnly(True); l.addWidget(self.report); self.progress=QProgressBar(); self.progress.hide(); l.addWidget(self.progress)
        from studio import Studio
        self.holes.setMaximumHeight(72)
        self.report.setMaximumHeight(80)
        row=QHBoxLayout()
        self.offset=QDoubleSpinBox()
        self.offset.setRange(.01,10000)
        self.offset.setValue(10)
        self.bands=QSpinBox()
        self.bands.setRange(2,100)
        self.bands.setValue(3)
        self.studio=Studio(self.offset,self.bands)
        l.insertWidget(3,self.studio,1)
        self.resize(1220,900)
        self.auto=QPushButton('Fill all holes → Reduce → Export 3 parts')
        self.auto.setEnabled(False)
        self.buttons.append(self.auto)
        self.auto.clicked.connect(self.process_scan)
        for widget in [QLabel('Overlap mm'),self.offset,self.auto]:
            row.addWidget(widget)
        l.addLayout(row)
    def process_scan(self):
        from pipeline import process
        if self.holes.count() and QMessageBox.question(self,'Fill all boundaries?',
                'This will cap every listed opening, including intentional openings. Continue?')!=QMessageBox.StandardButton.Yes:
            return
        folder=QFileDialog.getExistingDirectory(self,'Choose parent folder for new output')
        if folder:
            cuts=self.studio.cuts()
            args=(self.mesh,folder,self.target.value(),self.tol.value(),self.offset.value(),self.bands.value(),cuts)
            self.run(lambda: (*process(*args),None), 'Full export')
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls() and len(e.mimeData().urls())==1:e.acceptProposedAction()
    def dropEvent(self,e):
        if not self.worker:self.load(e.mimeData().urls()[0].toLocalFile())
    def open(self):
        p,_=QFileDialog.getOpenFileName(self,'Select scan',self.settings.value('last',''),'3D meshes (*.stl *.obj *.ply)');
        if p:self.load(p)
    def load(self,p):
        if not p or Path(p).suffix.lower() not in ('.stl','.obj','.ply'):return
        self.run(lambda:(lambda m:(m,status.analyze(m),p))(status.load(p)), f'Load {p}')
    def failed(self,message):
        location=str(LOG_PATH) if LOG_PATH.exists() else 'Run console'
        self.report.appendPlainText(message)
        QMessageBox.critical(self,'Processing failed',message+'\n\nLog: '+location)

    def run(self,fn,operation):
        if self.worker:return
        for b in [*self.buttons,self.studio,self.offset,self.bands]:b.setEnabled(False)
        self.progress.setRange(0,0); self.progress.show(); self.worker=Worker(fn); self.worker.setObjectName(operation); log.info("Starting | %s",operation); self.worker.done.connect(self.result); self.worker.failed.connect(self.failed); self.worker.finished.connect(self.finished); self.worker.start()
    def result(self,data):
        m,report,p=data; self.mesh=m
        log.info('Mesh | faces=%d holes=%d irregular_boundaries=%s nonmanifold_edges=%s',
                 len(m.faces),len(report.get('holes',[])),report.get('irregular_boundaries'),report.get('nonmanifold_edges'))
        self.studio.load(m,bool(p))
        if p:self.source=p; self.path.setText(p); self.settings.setValue('last',str(Path(p).parent))
        self.holes.clear()
        for i,h in enumerate(report.get('holes',[])):
            self.holes.addItem(f"{i+1}: perimeter {h['perimeter']:.3f} | center {npformat(h['center'])} | size {npformat(h['size'])} | circularity {h['circularity']:.2f} | planarity {h['planarity']:.3f}")
        self.report.setPlainText(json.dumps(report,indent=2))
        if 'printer' in report:
            lines=[report['output']]
            for i,pose in enumerate(report['printer'],1):
                state='Fits K2' if pose['fits_350'] else 'No fit found'
                lines.append(f"{i}: {state} | {npformat(pose['size_mm'])} mm")
            QMessageBox.information(self,'K2 Plus / 350 mm','\n'.join(lines))
    def finished(self):
        self.worker.deleteLater(); self.worker=None; self.progress.hide(); self.browse.setEnabled(True)
        for b in [self.studio,self.offset,self.bands]:b.setEnabled(True)
        for b in self.buttons[1:]:b.setEnabled(self.mesh is not None)
    def optimize(self):
        m=self.mesh; target=self.target.value(); tol=self.tol.value()
        def job():
            out,r=reducer.reduce_mesh(m,target,tol); return out,dict(status.analyze(out),reduction=r),None
        self.run(job, f'Reduce target={target} tolerance={tol}')
    def patch(self):
        ids=[self.holes.row(x) for x in self.holes.selectedItems()]; m=self.mesh
        if ids and QMessageBox.question(self,'Confirm','Fill selected boundaries only?')==QMessageBox.StandardButton.Yes:self.run(lambda:(*repair.repair(m,ids),None), f'Repair holes {ids}')
    def export(self):
        p,_=QFileDialog.getSaveFileName(self,'Export',str(Path(self.source).with_suffix(''))+'_edited.stl','STL (*.stl)')
        if not p:return
        if Path(p).resolve()==Path(self.source).resolve():QMessageBox.warning(self,'Protected','Choose a different output file');return
        try:
            self.mesh.export(p)
            log.info('Saved %s',p)
        except Exception as e:
            log.exception('Export failed | %s',p)
            self.failed(str(e))
    def closeEvent(self,e):
        if self.worker:e.ignore()
        else:
            self.studio.canvas.Finalize()
            e.accept()
def npformat(v):return ', '.join(f'{x:.2f}' for x in v)
if __name__=='__main__':
    app=QApplication(sys.argv); app.setStyle('Fusion'); w=Window(); w.show(); sys.exit(app.exec())
