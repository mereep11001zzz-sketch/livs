"""P2.49 candidate on the P2.48a editable adult masters. Blender axes, mm."""
import sys,json
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from thigh import points,store_key,tris
from segments import Blueprint
from thorax import Chest

# Heights and AP positions are individual sculpt stations. They are not
# anthropometric measurements or population estimates.
profiles={
 'M':dict(z=[1043,1168,1430,1556],arc=[(1043,5),(1090,-16),(1130,-22),(1190,-7),(1250,5),(1330,26),(1380,33),(1430,28),(1510,14),(1556,20)],
  stern=[(1195,-118),(1230,-124),(1300,-124),(1380,-98),(1420,-78)],
  radius=[62,81,96,105,114,119,122,121,117,110,97,78],plate=[(1250,57,55,5),(1300,75,72,25),(1380,104,82,49),(1415,109,83,49),(1432,100,82,30)]),
 'F':dict(z=[998,1103,1319,1415],arc=[(998,7),(1040,-7),(1100,-23),(1160,-34),(1190,-34),(1220,-23),(1290,-4),(1320,2),(1390,5),(1415,9)],
  stern=[(1110,-89),(1170,-97),(1240,-97),(1280,-85),(1310,-69)],
  radius=[48,60,71,78,83,85,85,83,81,75,67,58],plate=[(1180,46,5,4),(1220,55,14,17),(1280,71,26,22),(1310,79,31,32),(1322,84,34,20)])}

def unit(v):return v/np.linalg.norm(v)
def xyz(x,y,z):return np.array([x,y,z],float)
def sample(pairs,z):return np.interp(z,*np.asarray(pairs).T)
def remap(o,s):
 m=s=='M'
 profile=profiles[s]
 z0,z1,z2,z3=profile['z']
 def back(z):return sample(profile['arc'],z)
 def breast(z):return sample(profile['stern'],z)
 p=points(o)
 old=p.copy()
 regions={}
 def sweep(start,n,path,r,h,taper=.9):
  # Seven rings per closed segment. Transport the radial basis along
  # the curve to avoid flipping at sagittal or transverse crossings.
  mids=np.array([path(t) for t in np.linspace(0,1,7)])
  w=unit(mids[1]-mids[0])
  u=xyz(0,0,1) if abs(w[2])<.8 else xyz(1,0,0)
  for j,c in enumerate(mids):
   axis=unit(mids[min(j+1,6)]-mids[max(j-1,0)])
   u=unit(u-axis*(u@axis))
   v=np.cross(axis,u)
   angles=np.arange(n)*np.pi*2/n
   factor=taper+(1-taper)*np.sin(np.pi*j/6)
   q=c+factor*(r*np.cos(angles)[:,None]*u+h*np.sin(angles)[:,None]*v)
   k=start+j*n
   p[k:k+n]=q
 def line(start,n,a,b,r,h,taper=.9):
  sweep(start,n,lambda t:a*(1-t)+b*t,r,h,taper)
 def register(name,start,end):
  assert np.all(np.linalg.norm(p[start:end]-old[start:end],axis=1)>.0001)
  regions[name]=[start,end]
 levels=np.r_[np.linspace(z0,z1,6),np.linspace(z1,z2,13)[1:],np.linspace(z2,z3,8)[1:]]
 for k,(a,b) in enumerate(zip(levels,levels[1:])):
  idx=2016+175*k
  z=(a+b)/2
  y=back(z)
  cervical=k>=17
  label='L'+str(5-k) if k<5 else 'T'+str(17-k) if k<17 else 'C'+str(24-k)
  if k==23:
   for part,(n,i) in enumerate([(10,idx),(7,idx+70),(8,idx+119)]):
    def ring(t):
     phase=(part+t)*2*np.pi/3
     return xyz((17 if m else 13)*np.sin(phase),y+(10 if m else 7)*np.cos(phase),z)
    sweep(i,n,ring,3.2,2.2,1)
   line(1946,10,xyz(0,back(a-6),a-6),xyz(0,y,z+2),3.5,3.,.72)
   register('Dens',1946,2016)
  else:
   r=np.interp(k,[0,5,16,17,22],[20,17,12,10,8])*(1 if m else .88)
   gap=(b-a)*.10
   line(idx,10,xyz(0,back(a+gap),a+gap),xyz(0,back(b-gap),b-gap),r,.71*r,.92)
   length=np.interp(k,[0,4,8,14,17,22],[31,34,38,39,22,15])*(1 if m else .82)
   height=z-(b-a)*(.29 if k<5 or cervical else .68)
   line(idx+70,7,xyz(0,y+.53*r,z+1),xyz(0,y+length,height),.28*r,.25*r,.63)
   span=(1.72 if not cervical else 1.86)*r
   sweep(idx+119,8,lambda t:xyz(span*(2*t-1),y+r*(.63+.4*(2*t-1)**2),z+1),.22*r,.22*r,.81)
  register(label,idx,idx+175)
 def stern(t):
  z=profile['stern'][0][0]+t*(profile['stern'][-1][0]-profile['stern'][0][0])
  return xyz(0,breast(z),z)
 sweep(6286,10,stern,14 if m else 11,4,.57)
 register('Sternum',6286,6356)
 offset=6356
 for sign,side in ((1,'L'),(-1,'R')):
  prev=None
  for rib,radius in enumerate(profile['radius'],1):
   n=9 if rib<=10 else 5 if rib==11 else 4
   j=17-rib
   z=(levels[j]+levels[j+1])/2
   base=back(z)
   # The rib's head lies by the body of its own thoracic vertebra.
   # A separate anterior section marks the costal cartilage.
   shoulder=(z2-z1)/12
   end_z=z-shoulder*(1.0+.2*rib)
   anterior=breast(end_z)
   post=base+(20 if m else 14)
   depth=(post-anterior)*.5
   def path(t):
    angle=t*np.pi
    x=radius*np.sin(angle)+12*(1-t)**6
    y=post-depth*(1-np.cos(angle))-(post-base)*(1-t)**9
    zz=z-(z-end_z)*(1-np.cos(angle))*.5-shoulder*.52*np.sin(angle)**2
    return xyz(sign*x,y,zz)
   through=.84 if rib<=7 else .78 if rib<=10 else .51 if rib==11 else .39
   arc=[path(t) for t in np.linspace(0,through,n if rib<=10 else n+1)]
   if rib<=7:arc.append(xyz(sign*10,anterior,end_z))
   elif rib<=10:arc.append(.7*prev[-2]+.3*prev[-1])
   assert len(arc)==n+1
   start=offset
   for k,(a,b) in enumerate(zip(arc,arc[1:])):
    line(offset,6,a,b,3.9 if m else 3.1,3 if m else 2.6,.98)
    offset+=42
   register('Rib'+str(rib)+side,start,offset-(42 if rib<=10 else 0))
   if rib<=10:register('Costal'+str(rib)+side,offset-42,offset)
   prev=arc
 assert offset==14672
 # Two distinct plates. The superior ridge travels towards the acromion.
 for sign,side,idx in [(1,'L',14994),(-1,'R',16814)]:
  bands=np.array(profile['plate'])
  for j,z in enumerate(np.linspace(bands[0,0],bands[-1,0],7)):
   x,y,width=[np.interp(z,bands[:,0],bands[:,k]) for k in [1,2,3]]
   for i in range(12):
    phase=i*np.pi/6
    u=width*np.cos(phase)
    p[idx+12*j+i]=xyz(sign*x+u,y-sign*u*.19+4*np.sin(phase),z)
  a,b,c=([70,92,1378],[134,84,1413],[181,21,1446]) if m else ([58,39,1286],[105,38,1316],[148,10,1331])
  sweep(idx+84,10,lambda t:((1-t)**2*np.array(a)+2*t*(1-t)*np.array(b)+t*t*np.array(c))*[sign,1,1],7,6,.74)
  register('Scapula'+side,idx,idx+154)
 ids=np.concatenate([np.arange(lo,hi) for lo,hi in regions.values()])
 assert len(np.unique(ids))==len(ids)
 fields=Blueprint(s).fields(p[ids])
 for k,v in Chest(s).field(p[ids][:,[0,2,1]]*[1,1,-1]).items():
  if k in ('RibWidth','RibDepth'):fields[k]=v[:,[0,2,1]]*[1,-1,1]
 for key in o.data.shape_keys.key_blocks:
  val=points(o,key.name)
  val[ids]=p[ids]+fields.get(key.name,0.)
  store_key(o,key.name,val)
 o.data.vertices.foreach_set('co',(p*.001).astype('f').ravel())
 o.data.update()
 o['axial']=json.dumps(regions,separators=(',',':'))
 return regions

if __name__=='__main__':
 out=Path(sys.argv[-1]).resolve()
 assert out.name=='Adults.blend' and not out.exists()
 for s in 'MF':
  o=bpy.data.objects['Structure'+s]
  assert 'axial' not in o
  print(s,len(remap(o,s)))
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
