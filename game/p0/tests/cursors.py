from ctypes import *
from PIL import Image
from struct import pack
u,g=windll.user32,windll.gdi32
for func in [u.LoadCursorW,u.LoadImageW,g.CreateCompatibleDC,g.SelectObject,g.CreateDIBSection]:
    func.restype=c_void_p
dc=c_void_p(g.CreateCompatibleDC(0))
ptr=c_void_p()
w,h=384,160
bmp=c_void_p(g.CreateDIBSection(dc,pack('IiiHHIIIIII',40,w,-h,1,32,0,0,0,0,0,0),0,byref(ptr),0,0))
prev=c_void_p(g.SelectObject(dc,bmp))
for i in range(4):
    g.PatBlt(dc,96*i,0,96,h,0x00ff0062 if i%2==0 else 0x00000042)
for i,label in enumerate(('aero_arrow','beam','aero_arrow','beam_i')):
    c=c_void_p(u.LoadCursorW(0,32512+i%2)) if i<2 else c_void_p(u.LoadImageW(0,'C:\\Windows\\Cursors\\'+label+'.cur',2,0,0,16))
    print(label,c is not None)
    for j in range(4):
        assert u.DrawIconEx(dc,96*j+14,i*40,c,0,0,j,0,3)
g.GdiFlush()
image=Image.frombytes('RGB',(w,h),string_at(ptr,w*h*4),'raw','BGRX')
image.resize((w*2,h*2),Image.Resampling.NEAREST).save('system.png')
g.SelectObject(dc,prev)
g.DeleteObject(bmp)
g.DeleteDC(dc)
