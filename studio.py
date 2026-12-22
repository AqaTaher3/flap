import numpy as np
from PySide6.QtCore import QTimer, Qt, QEvent
from PySide6.QtWidgets import (QWidget,QHBoxLayout,QVBoxLayout,QGridLayout,
    QDoubleSpinBox,QPushButton,QLabel,QCheckBox,QComboBox)
from vtkmodules.qt.QVTKRenderWindowInteractor import QVTKRenderWindowInteractor
import vtkmodules.vtkRenderingOpenGL2
from vtkmodules.vtkInteractionStyle import vtkInteractorStyleTrackballCamera
from vtkmodules.vtkRenderingCore import vtkCoordinate,vtkActor2D,vtkPolyDataMapper2D,vtkRenderer,vtkActor,vtkPolyDataMapper,vtkCellPicker
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkPolyData,vtkCellArray,vtkStaticCellLocator
from vtkmodules.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
from lap import layout

COLORS=[(1,.55,.12),(.12,.88,.86)]


def surface(vertices,faces=None):
    points=vtkPoints()
    points.SetData(numpy_to_vtk(np.ascontiguousarray(vertices,dtype=float),deep=True))
    data=vtkPolyData()
    data.SetPoints(points)
    cells=vtkCellArray()
    if faces is None:
        cells.InsertNextCell(len(vertices))
        for i in range(len(vertices)):
            cells.InsertCellPoint(i)
        data.SetLines(cells)
    else:
        cells.SetData(3,numpy_to_vtkIdTypeArray(np.ascontiguousarray(faces,dtype=np.int64).ravel(),deep=True))
        data.SetPolys(cells)
    return data


class Studio(QWidget):
    def __init__(self,offset,bands):
        super().__init__()
        self.offset,self.bands=offset,bands
        self.mesh=self.model=None
        self.guides=[]
        layout=QHBoxLayout(self)
        self.canvas=QVTKRenderWindowInteractor(self)
        self.canvas.setMinimumSize(420,320)
        layout.addWidget(self.canvas,1)
        win=self.canvas.GetRenderWindow()
        win.SetMultiSamples(0)
        self.scene=vtkRenderer()
        self.scene.SetBackground(.045,.07,.11)
        self.scene.SetBackground2(.15,.21,.28)
        self.scene.GradientBackgroundOn()
        self.scene.UseFXAAOn()
        win.AddRenderer(self.scene)
        self.inter=win.GetInteractor()
        self.inter.SetInteractorStyle(vtkInteractorStyleTrackballCamera())
        self.inter.AddObserver('RightButtonPressEvent',self.pick,1)
        self.scene.GetActiveCamera().ParallelProjectionOn()
        side=QVBoxLayout()
        layout.addLayout(side)
        self.manual=QCheckBox('Manual XYZ  /  mm')
        side.addWidget(self.manual)
        self.panel=QWidget()
        grid=QGridLayout(self.panel)
        grid.setContentsMargins(0,0,0,0)
        self.fields=[]
        for j,name in enumerate('XYZ'):
            grid.addWidget(QLabel(name),0,j+1)
        self.active=QComboBox()
        for i,name in enumerate(['1 Start','1 End','2 Start','2 End']):
            self.active.addItem(name)
            label=QLabel(name)
            label.setStyleSheet('color: '+('#ef9320' if i<2 else '#10ada5'))
            grid.addWidget(label,i+1,0)
            for j in range(3):
                field=QDoubleSpinBox()
                field.setDecimals(4)
                field.setRange(-1e9,1e9)
                field.setMaximumWidth(102)
                field.setKeyboardTracking(False)
                self.fields.append(field)
                grid.addWidget(field,i+1,j+1)
        side.addWidget(self.panel)
        row=QHBoxLayout()
        side.addLayout(row)
        row.addWidget(QLabel('Right-click to set'))
        row.addWidget(self.active)
        self.axis=QComboBox()
        self.axis.addItems(['X','Y','Z'])
        self.axis.setCurrentIndex(1)
        self.angle=QDoubleSpinBox()
        self.angle.setRange(-180,180)
        self.angle.setSuffix('°')
        grid.addWidget(QLabel('Travel'),5,0)
        grid.addWidget(self.axis,5,1)
        grid.addWidget(QLabel('Tilt'),5,2)
        grid.addWidget(self.angle,5,3)
        self.panel.setEnabled(False)
        self.manual.toggled.connect(self.panel.setEnabled)
        self.manual.toggled.connect(lambda on:bands.setMinimum(3 if on else 2))
        self.stroke=None
        self.preview=vtkActor2D()
        self.penmap=vtkPolyDataMapper2D()
        self.preview.SetMapper(self.penmap)
        self.preview.GetProperty().SetLineWidth(3)
        self.preview.PickableOff()
        self.preview.VisibilityOff()
        self.scene.AddActor(self.preview)
        self.readout=QLabel('X —    Y —    Z —   mm')
        self.readout.setStyleSheet('background:#102032;color:#78efe2;padding:7px;font: bold 13px Consolas')
        side.addWidget(self.readout)
        penrow=QHBoxLayout()
        self.pencil=QPushButton('✎ Draw cut')
        self.pencil.setCheckable(True)
        self.pencil.setStyleSheet('QPushButton:checked{background:#126964;color:white;}')
        self.cut_number=QComboBox()
        self.cut_number.addItems(['1 · Orange','2 · Teal'])
        penrow.addWidget(self.pencil)
        penrow.addWidget(self.cut_number)
        side.addLayout(penrow)
        self.help=QLabel('Left drag rotates · Middle drag pans · Wheel zooms')
        side.addWidget(self.help)
        self.pencil.toggled.connect(self.pencil_mode)
        self.canvas.setMouseTracking(True)
        self.canvas.installEventFilter(self)
        row=QHBoxLayout()
        side.addLayout(row)
        for title,direction in [('Top',(0,0,1)),('Front',(0,-1,0)),('Side',(1,0,0)),('Iso',(1,-1,1))]:
            button=QPushButton(title)
            button.clicked.connect(lambda _,d=direction:self.fit(d))
            row.addWidget(button)
        self.info=QLabel('Open a scan')
        self.info.setWordWrap(True)
        self.feedback=QLabel()
        self.feedback.setWordWrap(True)
        side.addWidget(self.feedback)
        side.addWidget(self.info)
        side.addStretch()
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.draw)
        for field in [*self.fields,offset,bands,self.angle]:
            field.valueChanged.connect(self.schedule)
        self.manual.toggled.connect(self.schedule)
        self.axis.currentIndexChanged.connect(self.schedule)

    def pencil_mode(self, enabled):
        self.cancel_stroke()
        self.canvas.setCursor(Qt.CrossCursor if enabled else Qt.ArrowCursor)
        self.help.setText('Drag on surface · Esc cancels · Turn off to rotate' if enabled
                          else 'Left drag rotates · Middle drag pans · Wheel zooms')

    def cancel_stroke(self):
        self.stroke=None
        self.preview.VisibilityOff()
        self.canvas.update()

    def hit(self, pos):
        width,height=self.canvas.GetRenderWindow().GetSize()
        x=round(pos.x()*width/max(1,self.canvas.width()))
        y=height-1-round(pos.y()*height/max(1,self.canvas.height()))
        point=None
        if self.picker.Pick(x,y,0,self.scene):
            point=self.picker.GetPickPosition()
        self.readout.setText('   '.join(f'{k} {v:.3f}' for k,v in zip('XYZ',point))+' mm'
                             if point else 'X —    Y —    Z —   mm')
        return (x,y,0),point

    def edge_hit(self,start,end):
        # Search back along the drawn segment, even if Qt skipped mouse moves.
        delta=np.subtract(start,end)
        length=np.linalg.norm(delta)
        scale=self.canvas.GetRenderWindow().GetSize()[0]/max(1,self.canvas.width())
        if length>=4:
            for distance in range(1,int(min(length-3,18*scale))+1):
                x,y,_=np.rint(end+delta*(distance/length)).astype(int)
                if self.picker.Pick(int(x),int(y),0,self.scene):
                    return (x,y,0),self.picker.GetPickPosition()
        if self.last_hit and np.linalg.norm(np.subtract(end,self.last_hit[0]))<=30*scale:
            return self.last_hit
        return end,None

    def eventFilter(self,obj,event):
        if obj is not self.canvas or self.mesh is None or not self.isEnabled():
            return False
        kind=event.type()
        if kind==QEvent.Leave:
            self.readout.setText('X —    Y —    Z —   mm')
        if kind==QEvent.KeyPress and event.key()==Qt.Key_Escape:
            self.cancel_stroke()
            return True
        if kind==QEvent.MouseMove:
            if self.stroke:
                start,_,index=self.stroke
                end,point=self.hit(event.position())
                if point:
                    self.last_hit=(end,point)
                self.penmap.SetInputData(surface([start,end]))
                self.preview.GetProperty().SetColor(*(COLORS[index] if point else (1,.2,.2)))
                self.preview.VisibilityOn()
                self.canvas.update()
                return True
            if not event.buttons():
                self.hit(event.position())
        if not self.pencil.isChecked():
            return False
        if self.stroke and kind in (QEvent.Wheel,QEvent.MouseButtonPress):
            return True
        if kind not in (QEvent.MouseButtonPress,QEvent.MouseButtonRelease) or event.button()!=Qt.LeftButton:
            return False
        screen,point=self.hit(event.position())
        if kind==QEvent.MouseButtonPress:
            self.canvas.setFocus()
            self.feedback.clear()
            self.last_hit=None
            if point:
                self.stroke=(screen,point,self.cut_number.currentIndex())
            else:
                self.info.setText('Start on the scan surface')
        elif self.stroke:
            start,a,index=self.stroke
            snapped=point is None
            if snapped:
                screen,point=self.edge_hit(start,screen)
            self.cancel_stroke()
            if point is None or np.linalg.norm(np.subtract(screen,start))<4:
                self.feedback.setText('Not saved. Release on the scan or close to its edge.')
                return True
            note=' (snapped to edge)' if snapped else ''
            self.feedback.setText(f'Cut {index+1} recorded{note}. Check preview below.')
            self.manual.setChecked(True)
            self.setpoint(index*2,a)
            self.setpoint(index*2+1,point)
            self.cut_number.setCurrentIndex(1-index)
            self.active.setCurrentIndex(2*(1-index))
            self.schedule()
        return True

    def schedule(self,*args):
        self.timer.start(20)

    def fit(self,direction):
        camera=self.scene.GetActiveCamera()
        camera.SetFocalPoint(0,0,0)
        camera.SetPosition(*direction)
        camera.SetViewUp(*( (0,1,0) if direction==(0,0,1) else (0,0,1) ))
        self.scene.ResetCamera()
        self.canvas.GetRenderWindow().Render()

    def actor(self,data,color):
        mapper=vtkPolyDataMapper()
        mapper.SetInputData(data)
        mapper.StaticOn()
        actor=vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(*color)
        actor.PickableOff()
        self.scene.AddActor(actor)
        return actor

    def load(self,mesh,new):
        self.cancel_stroke()
        self.readout.setText('X —    Y —    Z —   mm')
        if new:
            self.feedback.clear()
            self.pencil.setChecked(False)
            self.cut_number.setCurrentIndex(0)
        self.mesh=mesh
        if self.model:
            self.scene.RemoveActor(self.model)
        data=surface(mesh.vertices,mesh.faces)
        data.GetPointData().SetNormals(numpy_to_vtk(np.ascontiguousarray(mesh.vertex_normals,dtype=np.float32),deep=True))
        self.model=self.actor(data,(.72,.79,.88))
        self.model.PickableOn()
        self.model.GetProperty().SetInterpolationToPhong()
        self.model.GetProperty().SetAmbient(.19)
        self.locator=vtkStaticCellLocator()
        self.locator.SetDataSet(data)
        self.locator.BuildLocator()
        self.picker=vtkCellPicker()
        self.picker.SetTolerance(.00001)
        self.picker.AddLocator(self.locator)
        if new:
            self.axis.setCurrentIndex(1)
            self.angle.setValue(0)
            self.active.setCurrentIndex(0)
            lo,hi=mesh.bounds
            for i in range(4):
                self.setpoint(i,[lo[0]+mesh.extents[0]*(1+i//2)/3,mesh.bounds[i%2,1],(lo[2]+hi[2])/2])
        self.draw()
        if new:
            self.fit((0,0,1))

    def setpoint(self,i,point):
        for field,value in zip(self.fields[3*i:3*i+3],point):
            field.setValue(float(value))

    def pick(self,obj,event):
        if self.mesh is None or not self.isEnabled():
            return
        if self.picker.Pick(*obj.GetEventPosition(),0,self.scene):
            i=self.active.currentIndex()
            self.manual.setChecked(True)
            self.setpoint(i,self.picker.GetPickPosition())
            self.active.setCurrentIndex((i+1)%4)
            self.schedule()

    def cuts(self):
        if self.manual.isChecked():
            return dict(lap=True,points=np.array([f.value() for f in self.fields]).reshape(2,2,3).tolist(),
                        axis=self.axis.currentIndex(),angle=self.angle.value())
        return dict(lap=True,points=None,axis=1,angle=0)

    def draw(self):
        if self.mesh is None:
            return
        for actor in self.guides:
            self.scene.RemoveActor(actor)
        self.guides.clear()
        cuts=self.cuts()
        if cuts['points']:
            for pair,color in zip(cuts['points'],COLORS):
                # Draw the reference segment over the scan even on convex shells.
                coords=vtkCoordinate()
                coords.SetCoordinateSystemToWorld()
                mapper=vtkPolyDataMapper2D()
                mapper.SetTransformCoordinate(coords)
                mapper.SetInputData(surface(pair))
                segment=vtkActor2D()
                segment.SetMapper(mapper)
                segment.PickableOff()
                segment.GetProperty().SetColor(*color)
                segment.GetProperty().SetLineWidth(3)
                self.scene.AddActor(segment)
                self.guides.append(segment)
                data=surface(pair)
                cells=vtkCellArray()
                for i in (0,1):
                    cells.InsertNextCell(1,[i])
                data.SetVerts(cells)
                data.SetLines(vtkCellArray())
                actor=self.actor(data,color)
                actor.GetProperty().SetPointSize(13)
                actor.GetProperty().RenderPointsAsSpheresOn()
                self.guides.append(actor)
        try:
            strips,frame,_,z,back=layout(self.mesh,self.offset.value(),cuts)
            pad=np.linalg.norm(self.mesh.extents)
            paths=[edge for strip in strips for edge in (strip[:2],strip[2:])]
            for path,color in zip(paths,[COLORS[0]]*2+[COLORS[1]]*2):
                n=len(path)
                vertices=np.vstack([np.column_stack((path,np.full(n,h))) for h in (z-pad*.005,back+pad*.005)])@frame.T
                faces=[]
                for i in range(n-1):
                    faces.extend([[i,i+1,i+n],[i+n,i+1,i+n+1]])
                sheet=self.actor(surface(vertices,faces),color)
                sheet.GetProperty().SetOpacity(.32)
                sheet.GetProperty().LightingOff()
                self.guides.append(sheet)
                for edge in (vertices[:n],vertices[n:]):
                    line=self.actor(surface(edge),color)
                    line.GetProperty().SetLineWidth(3)
                    self.guides.append(line)
            self.info.setText('Overlap limits · Top goes right / bottom left')
        except ValueError as error:
            self.info.setText(str(error))
        self.scene.ResetCameraClippingRange()
        self.canvas.GetRenderWindow().Render()
