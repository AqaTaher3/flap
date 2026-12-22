import main,trimesh,time
from PySide6.QtCore import Qt
app=main.QApplication([])
w=main.Window()
w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
w.show()
app.processEvents()
s=w.studio
m=trimesh.creation.icosphere(subdivisions=7,radius=50)
w.result((m,{},'sphere.stl'))
app.processEvents()
x,y=s.inter.GetRenderWindow().GetSize()
from PySide6.QtTest import QTest
QTest.mouseClick(s.canvas,Qt.MouseButton.RightButton)
app.processEvents()
print('pick',s.cuts(),flush=True)
assert s.cuts()['points'][0][0][2]>49
from PySide6.QtCore import QPoint
s.pencil.click()
center=s.canvas.rect().center()
for i,dx in enumerate((-25,25)):
    a=center+QPoint(dx,-32)
    b=center+QPoint(dx,32)
    QTest.mouseMove(s.canvas,a)
    QTest.mousePress(s.canvas,Qt.LeftButton,pos=a)
    assert '—' not in s.readout.text()
    QTest.mouseMove(s.canvas,b)
    assert s.preview.GetVisibility()
    QTest.mouseRelease(s.canvas,Qt.LeftButton,pos=b)
    first,last=s.cuts()['points'][i]
    assert first[1]>0>last[1] and first[0]*dx>0
    assert not s.preview.GetVisibility()
before=s.cuts()
QTest.mousePress(s.canvas,Qt.LeftButton,pos=center)
QTest.keyClick(s.canvas,Qt.Key_Escape)
QTest.mouseRelease(s.canvas,Qt.LeftButton,pos=b)
assert before==s.cuts()
QTest.mousePress(s.canvas,Qt.LeftButton,pos=center)
QTest.mouseRelease(s.canvas,Qt.LeftButton,pos=QPoint(2,2))
assert before==s.cuts() and '—' in s.readout.text()
from PySide6.QtCore import QEvent,QPointF
from PySide6.QtGui import QMouseEvent
app.sendEvent(s.canvas,QMouseEvent(QEvent.MouseMove,QPointF(center),QPointF(s.canvas.mapToGlobal(center)),Qt.NoButton,Qt.NoButton,Qt.NoModifier))
assert '—' not in s.readout.text()
# Release a few pixels past the silhouette, with no intermediate move.
edge=next(center+QPoint(0,i) for i in range(1,center.y()) if s.hit(center+QPoint(0,i))[1] is None)
QTest.mousePress(s.canvas,Qt.LeftButton,pos=center)
QTest.mouseRelease(s.canvas,Qt.LeftButton,pos=edge+QPoint(0,4))
assert 'snapped' in s.feedback.text() and s.cuts()!=before
assert s.cuts()['points'][0][1][1]<-40
s.pencil.click()
s.draw()
assert len([a for a in s.guides if a.IsA('vtkActor2D')])==2
s.draw()
camera=s.scene.GetActiveCamera()
t=time.perf_counter()
for i in range(20):
    camera.Azimuth(2)
    s.canvas.GetRenderWindow().Render()
print('faces',len(m.faces),'fps',20/(time.perf_counter()-t),flush=True)
w.close()
