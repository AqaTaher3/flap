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
s.draw()
camera=s.scene.GetActiveCamera()
t=time.perf_counter()
for i in range(20):
    camera.Azimuth(2)
    s.canvas.GetRenderWindow().Render()
print('faces',len(m.faces),'fps',20/(time.perf_counter()-t),flush=True)
w.close()
