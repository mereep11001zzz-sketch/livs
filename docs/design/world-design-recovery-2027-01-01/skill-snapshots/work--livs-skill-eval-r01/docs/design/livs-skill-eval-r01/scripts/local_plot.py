"""Plot the metric miss. Geometry controls never enter the model scorecard."""
import csv
import numpy as np
from PIL import Image
from geometry import cut,load_mesh,table,VIEWS
from plates import put,heading,raster,curve,A,RAW,DARK,OFFWHITE,GREEN,ORANGE,NAVY,MUTED,LIGHT
from ambiguity import alter

def render_path(name,changed):
    prefix=A/'controls/interior/images' if changed else (RAW if name in ('front','left','right','back') else A/'truth/hidden')
    return prefix/(name+'.png')

def measurements():
    stats=[]
    for k in VIEWS:
        a,b=(np.asarray(Image.open(render_path(k,x))) for x in (False,True))
        left,right=(v[:,:,3]>=128 for v in (a,b))
        mask=left&right
        delta=abs(a[mask,:3].astype(int)-b[mask,:3])
        changed=int((left!=right).sum())
        if k in ('front','left','right','back'):
            assert changed==0
        stats.append(dict(view=k,reference_area_pixels=int(left.sum()),alpha128_xor_pixels=changed,
                    mean_abs_rgb_code=float(delta.mean()),max_abs_rgb_code=int(delta.max())))
    table(A/'local/raster.csv',stats)

def plate():
    im,d=heading(1640,1360,'An outline can hide a dent','S01    /    SCORING LIMIT')
    put(d,46,153,'Both meshes passed the original geometric checks. A local section reveals the missed change.',22,MUTED)
    for i,(view,changed) in enumerate((('back',False),('back',True),('left',False),('left',True))):
        x=46+i*391
        put(d,x,218,view.upper()+'    /    '+('ALTERED' if changed else 'REFERENCE'),18,ORANGE if changed else GREEN,True)
        raster(im,x,257,render_path(view,changed),370,OFFWHITE)
    d.line((46,671,1594,671),fill=LIGHT,width=3)
    for i,(metric,explain) in enumerate((('0 pixels','changed in each of 4 masks'),('1.47 mm','mean P95 of hidden outlines'),
                      ('10.42 mm','largest vertex displacement'),('8.07 mm','peak local RMS distance'))):
        x=46+i*391
        put(d,x,718,metric,36,NAVY if i!=3 else ORANGE,True)
        put(d,x,778,explain,20,MUTED)
    d.line((46,839,1594,839),fill=LIGHT,width=3)
    v,f=load_mesh(A/'truth/mesh.json')
    vt=alter(v,True)
    put(d,46,877,'Cross-section at z = 46.37 mm',23,DARK,True)
    put(d,46,931,'Reference',20,GREEN,True)
    put(d,225,931,'Altered',20,ORANGE,True)
    for w,color in [(v,GREEN),(vt,ORANGE)]:
        p,_=cut(w,f,46.37)
        curve(d,p,367,1144,color,4.6,4)
    put(d,766,877,'Largest local error at each section',23,DARK,True)
    put(d,766,931,'Symmetric nearest-point RMS over a moving arc of about 5 mm',18,MUTED)
    with (A/'local/interior.csv').open() as f:
        profile=list(csv.DictReader(f))
    for y in (0,2,4,6,8):
        y0=1240-30*y
        d.line((833,y0,1562,y0),fill=LIGHT,width=2)
        put(d,811,y0,str(y),18,MUTED,False,'rm')
    for x in (0,35,70,105,140):
        xx=833+x*5.2
        put(d,xx,1260,str(x),18,MUTED,False,'mt')
    points=[(833+float(r['z_mm'])*5.2,1240-float(r['peak_rms_mm'])*30)for r in profile]
    d.line(points,fill=ORANGE,width=5,joint='curve')
    x,y=min(points,key=lambda p:p[1])
    d.ellipse((x-7,y-7,x+7,y+7),fill=ORANGE)
    put(d,1196,1310,'Height (mm)',19,NAVY,True,'mt')
    put(d,811,979,'mm',16,MUTED,False,'rm')
    im.save(A/'local/limit.png',optimize=True)
if __name__=='__main__':
    measurements()
    plate()
