"""Plot a common elbow section through a measured intersection and the two tendon tips."""
from pathlib import Path
import numpy as np
import sys,csv,json,hashlib
from PIL import Image,ImageDraw,ImageFont

ev=Path(__file__).resolve().parents[1]/'evidence'
current=ev/'insertion53'

def read_sample(label):
    expected=next(r for r in csv.DictReader((ev/label/'geometry.csv').open()) if r['n']=='669')
    path=current/(label+'.flex')
    sha=hashlib.sha256()
    def take(dtype,n):
        b=fp.read(int.from_bytes(fp.read(4),'little'))
        sha.update(b)
        return np.frombuffer(b,dtype).reshape(-1,n)
    layers=[]
    with path.open('rb') as fp:
        for _ in range(4):
            ix=take('<i',1).ravel()
            t=take('<i',3)
            v=take('<f',3).astype(float)*1000
            take('<f',3)
            order=np.argsort(ix)
            ix,v=ix[order],v[order]
            mapping=np.full(ix.max()+1,-1)
            mapping[ix]=np.arange(len(ix))
            assert mapping[t].min()>=0
            layers.append((v,mapping[t]))
        assert not fp.read(1)
    assert sha.hexdigest()==expected['sha256']
    v,t=layers[1]
    m,f=layers[2]
    f=f[(f.min(1)>=720)&(f.max(1)<960)]
    assert len(f)==476
    return v,t,m[720:960],f-720

def crossings(points,faces):
    a=faces[:,0]
    e=faces[:,1]-a
    f=faces[:,2]-a
    g=points[:,1]-points[:,0]
    h=np.cross(g[:,None],f)
    det=np.sum(h*e,axis=2)
    live=abs(det)>1e-9
    det[~live]=1.
    offset=points[:,0,None]-a
    u=(offset*h).sum(2)/det
    q=np.cross(offset,e)
    v=(q*g[:,None]).sum(2)/det
    t=(q*f).sum(2)/det
    mask=live&(u>=0)&(v>=0)&(u+v<=1)&(t>=0)&(t<=1)
    i,j=mask.nonzero()
    return points[i,0]+g[i]*t[i,j,None]

def cut(v,t):
    projected=(v-pole)@basis
    z=projected[:,2]
    ts=t[(z[t].min(1)<0)&(z[t].max(1)>=0)]
    segments=[]
    for face in ts:
        pair=[]
        for i,j in zip(face,np.roll(face,-1)):
            if (z[i]<0)!=(z[j]<0):
                q=projected[i]+(projected[j]-projected[i])*z[i]/(z[i]-z[j])
                pair.append(q[:2])
        assert len(pair)==2
        segments.append(pair)
    return np.asarray(segments)

def unit(x):return x/np.linalg.norm(x)
def intersections(a,b):
    if len(a)==0:return np.empty((0,3))
    return np.vstack([crossings(a[:,[i,(i+1)%3]],b) for i in range(3)])

old,new=[read_sample(x) for x in ['belly53','insertion53']]
v,t,m,f=old
assert np.array_equal(v,new[0][:len(v)])
hits=np.vstack([intersections(m[f],v[t]),intersections(v[t],m[f])])
assert len(hits)>0
pole=hits[0]
p,q=[x[2][-16:].mean(0) for x in (old,new)]
n=unit(np.cross(p-pole,q-pole))
vertical=unit((p+q)*.5-pole)
basis=np.stack((np.cross(vertical,n),vertical,n),axis=1)
print("plane mm",pole,"normal",n,"old and new centers",((np.array([p,q])-pole)@basis).round(3))
for sample in [old,new]:
    for x,y in (sample[:2],sample[2:]):
        lines=cut(x,y)
        print(lines.shape,lines.min((0,1)),lines.max((0,1)))

# Use the same bone outlines. The original trial only logged the
# humerus, which is byte-identical once both buffers are ordered.
from PIL import ImageDraw,ImageFont
def font(size,strong=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib.ttf' if strong else 'segoeui.ttf'),size)
S=2
plot=Image.new("RGB",(1320*S,732*S),'#0b1827')
pen=ImageDraw.Draw(plot)
def title(x,y,t,size,fill='#dceaf4',strong=False,align='la'):
    pen.text((x*S,y*S),t,fill=fill,font=font(size*S,strong),anchor=align)
title(42,20,'LIVS    /    ELBOW SECTION',18,'#76e3d6',True)
title(42,49,'Brachialis insertion during release',33,strong=True)
title(1274,59,'M     /     LOD 0     /     PROFILE 6     /     FRAME 669',16,'#a3b9ca',True,'ra')
colors=['#f4ce83','#79b6f1','#8799c6','#fc846c']
for i,(label,col) in enumerate(zip(['Humerus','Ulna','Radius','Brachialis'],colors)):
    x=[42,218,350,500][i]
    pen.line(((x*S,117*S),((x+25)*S,117*S)),fill=col,width=4*S)
    title(x+35,104,label,17)
title(1274,105,'Shared plane through the old crossing and both tip centers',16,'#97afbf',False,'ra')
bv,bt=new[:2]
for j,sample in enumerate((old,new)):
    px=34+640*j
    tile=Image.new("RGB",(610*S,445*S),'#11273b')
    draw=ImageDraw.Draw(tile)
    def pt(p):return (round((p[0]*10.4+308)*S),round((p[1]*10.4+108)*S))
    for x in range(-30,36,5):draw.line([pt((x,-20)),pt((x,40))],fill='#20394d',width=1)
    for y in range(-10,36,5):draw.line([pt((-33,y)),pt((34,y))],fill='#20394d',width=1)
    for k,(lo,hi) in enumerate(((0,208),(208,368),(368,544),(0,240))):
        mesh,tri=(bv,bt) if k<3 else sample[2:]
        paths=cut(mesh,tri[(tri.min(1)>=lo)&(tri.max(1)<hi)])
        for p1,p2 in paths:
            draw.line([pt(p1),pt(p2)],fill=colors[k],width=(4 if k==3 else 3)*S)
    tx,ty=pt(((sample[2][-16:].mean(0)-pole)@basis)[:2])
    draw.ellipse((tx-4*S,ty-4*S,tx+4*S,ty+4*S),fill='white')
    cx,cy=pt((0,0))
    draw.ellipse((cx-19*S,cy-19*S,cx+19*S,cy+19*S),outline='#fe967d' if not j else '#80dfcf',width=2*S)
    draw.line([(24*S,414*S),(128*S,414*S)],fill='#bacfdf',width=2*S)
    draw.text((24*S,383*S),'10 mm',font=font(16*S),fill='#b4c7d3')
    plot.paste(tile,(px*S,202*S))
    title(px+4,153,['P2.53d     /     6 intersecting pairs','P2.53h     /     0 intersecting pairs'][j],22,['#ffac9c','#8deadd'][j],True)
title(40,670,'Ring = previous crossing      •      Dot = tendon tip center      •      Lines show only tissue intersecting the plane.',17)
title(40,701,'Triangle counts use full 3D surfaces.  Slice orientation is fixed between trials.',15,'#a1b9cd')
plot.save(current/'section.png')
