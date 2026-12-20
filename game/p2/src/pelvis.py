"""Refit the adult proximal thigh on the P2.46 master in Blender. Units mm."""
import bpy,json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from thigh import Thigh,frame,tree,points,tris,store_key,ease
from segments import Blueprint

# Centre angles of successive septa. A radial cut through the deep and
# superficial parts should not see a wall of empty space between muscles.
COUNTS=dict(RF=10,VI=14,VL=20,VM=14,Add=16,MedHam=12,LatHam=12)
LIMITS=dict(RF=(-25,25),VI=(-25,25),VL=(25,118),VM=(-80,-25),
            Add=(-144,-80),MedHam=(-191,-144),LatHam=(118,169))
def wall(deg,t,r):
 # An offset plane cuts the deep arc at a larger angle. Evaluate from
 # actual radius so a narrow septum survives changes in muscle thickness.
 k=deg%360
 amp,drift={335:(-5,-1.5),25:(8.,3),118:(7.25,-4),169:(-5,3),216:(5,4),280:(5,3)}[k]
 return deg+drift*np.sin((t-.5)*7.)+np.degrees(np.arcsin(amp/np.maximum(17.,r))-np.arcsin(amp/48.))
def profile(leg,name,point,i,j,n):
 # i is the longitudinal station, j follows the outer and then inner arc.
 h,v=leg.h,leg.v
 t=(point-h)@v/(v@v)
 if name=='Add' and leg.s=='F' and i in (3,4):
  t=[.314,.375][i-3]
 original=np.degrees(np.arctan2((point-h)@leg.u,(point-h)@leg.w))
 width=COUNTS[name]//2
 outer=j<width
 f=(j if outer else 2*width-1-j)/(width-1)
 lo,hi=LIMITS[name]
 original+=(360 if original<lo-180 else -360 if original>hi+180 else 0)
 L=ease(t,.20,.314)*ease(t,.82,.69)
 if name=='RF':L*=ease(t,.754,.63)
 taper=.21+.79*ease(i/(n-1),0,.21)*ease(i/(n-1),1.,.76)
 if name=='RF':taper*=1.-.54*ease(i/(n-1),.72,1.)
 g=.5+(.5 if outer else -.5)*taper*(1.-.15*abs(2*f-1)**4)
 theta=original
 for _ in range(3):
  center,normal,r0,r1,d0,d1=leg.section(name,t,theta)
  radius=r0+g*(r1-r0)
  if name=='RF' and outer:radius-=1.8*ease(t,.24,.33)*ease(t,.63,.49)
  def sweep(r):
   a=wall(lo,t,r)+.79
   b=wall(hi,t,r)-.79
   return original*(1.-L)+L*(a+(b-a)*f)
  theta=sweep(radius)
 def at(r,phi):
  phi=np.radians(phi)
  return center+r*(leg.u*np.sin(phi)+leg.w*np.cos(phi))
 delta=d0+g*(d1-d0)
 return at(radius,theta),.5*(at(radius+delta,sweep(radius+delta))-at(radius-delta,sweep(radius-delta))),theta

def contact(bone,side,name,hip):
 # Find a patch of the anterior ilium or inferior pubic ramus on this rig.
 ps=points(bone)
 faces=tris(bone)
 root=bone.vertex_groups['Root'].index
 owned=np.array([v.groups[0].group==root for v in bone.data.vertices])
 faces=faces[owned[faces].all(1)]
 xyz=ps[faces]
 normals=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
 normals/=np.maximum(1.e-7,np.linalg.norm(normals,axis=1))[:,None]
 d=1 if side=='L' else -1
 if name=='RF':
  target=[d*86,-40,hip[2]+35]
  toward=[.30*d,-1.,-.13]
 else:
  target=[d*40,-25,hip[2]-61]
  toward=[.08*d,-.18,-1.]
 n=np.argmin(np.linalg.norm(xyz.mean(1)-target,axis=1)+35*(1.-normals@toward))
 face=faces[n]
 center=xyz[n].mean(0)
 normal=normals[n]
 return face,center,normal

def attach(o,bone,leg,name,lo,coords,settings):
 face,c,normal=contact(bone,leg.side,name,leg.h)
 m=COUNTS[name]
 d=leg.d
 # Fit an oval cross section entirely inside the source triangle.
 # Reuse its barycentric weights on every edited pelvic surface.
 u=np.array([d,0.,0.]) if name=='RF' else np.array([0.,-1.,0.])
 u-=normal*(normal@u);u/=np.linalg.norm(u)
 w=np.cross(normal,u)*d

 tri=points(bone)[face]
 uv=(tri-c)@np.array([u,w]).T
 bary=[]
 next_ring=[]
 if name=='RF':lead=np.array([d*3.,-13.,-26.])
 else:lead=np.array([d*2.,2.,-9.])
 for j in range(m):
  f=j if j<m//2 else m-1-j
  phase=(f+.5)*2*np.pi/m
  x=-np.cos(phase)
  y=np.sin(phase)*(1 if j<m//2 else -1)
  bary.append(np.linalg.solve(np.vstack((uv.T,np.ones(3))),[2.1*x,1.05*y,1.]))
  across=np.array([d,0.,0.]) if name=='RF' else np.array([-.23*d,-.973,0.])
  out=np.array([0.,-.91,.4]) if name=='RF' else np.array([-.95*d,.21,-.23])
  next_ring.append(c+lead+across*x*6.+out*y*1.75)
 bary=np.array(bary)
 if bary.min()<.02:bary=1./3.+(bary-1./3.)*(.31/(1./3.-bary.min()))
 coords[lo:lo+m]=bary@tri+normal*.12
 coords[lo+m:lo+2*m]=next_ring if name=='RF' else c+lead+.57*(np.array(next_ring)-c-lead)
 fixed=list(range(lo,lo+2*m))
 o.vertex_groups['Thigh'+leg.side].remove(fixed)
 root=o.vertex_groups.get('Root') or o.vertex_groups.new(name='Root')
 root.add(fixed,1.,'REPLACE')
 settings.append(dict(name=name,side=leg.side,first=lo,count=m,face=face.tolist(),weights=bary.tolist(),normal=normal.tolist()))

def pelvis(o,s,hip):
 # The legacy tube indices are part of the skinning and section contracts.
 # Preserve them while lofting each arch and iliac wing in the adult's hip frame.
 base=points(o)
 p=base.copy()
 f=s=='F'
 H=hip[2]
 # Root-owned lumbar segments and the sacral base sit behind the pelvic inlet.
 for lo,hi in [(2016,2716),(6216,6286)]:
  q=p[lo:hi]
  q[:,1]=(q[:,1]-41)*.60+10.
  if lo==6216:
   q[:,2]=H+(q[:,2]-H)*.85+9.+(12.*ease(q[:,2],H+15,H-22) if f else 0.)
   q[:,1]-=ease(q[:,2],H+30,H-20)*15.
 group=o.vertex_groups['Root'].index
 ids=np.flatnonzero([v.groups[0].group==group for v in o.data.vertices])
 for d,index,top in [(1,14672,15582),(-1,16492,17402)]:
  # Seven centres, transverse and anteroposterior half widths, one walk
  # around each ring. Derive a right-handed basis on both sides.
  def arch(start,width,centers,rx,ry,ref):
   c=np.array(centers,dtype=float)
   c[:,0]*=d;c[:,2]+=H
   dirs=np.gradient(c,axis=0)
   dirs/=np.linalg.norm(dirs,axis=1)[:,None]
   for i,(center,axis) in enumerate(zip(c,dirs)):
    u=ref-axis*(ref@axis)
    u/=np.linalg.norm(u)
    v=np.cross(axis,u)
    for j in range(width):
     t=j*2*np.pi/width
     delta=u*np.cos(t)*rx[i]+v*np.sin(t)*ry[i]
     # Iliac fossa and flare of the superior border.
     if start==index:
      delta[0]+=d*i/6*(4.-13.*np.sin(t)**2)
     p[start+i*width+j]=center+delta
  X=np.array([1.,0.,0.]);Z=np.array([0.,0.,1.])
  if f:
   fold=[[80,-8,-5],[81,-8,11],[86,-8,30],[92,-9,52],[100,-8,74],[105,-9,97],[103,-9,107]]
   width=[12,20,18,14,12,10,7]
   depth=[12,24,37,41,42,39,31]
   pub=[[12,-42,-31],[22,-39,-39],[35,-33,-45],[46,-24,-49],[56,-10,-50],[63,0,-48],[68,6,-44]]
   socket=[[66,5,-46],[69,7,-40],[72,7,-32],[74,4,-23],[76,1,-14],[78,-3,-8],[80,-8,-2]]
  else:
   fold=[[78,7,-4],[79,4,12],[84,-3,33],[87,-4,53],[91,-5,76],[94,-7,94],[92,-6,106]]
   width=[12,20,17,15,12,10,7]
   depth=[12,23,34,36,39,39,30]
   pub=[[10,-52,-35],[19,-47,-43],[29,-39,-51],[39,-25,-56],[51,-9,-60],[60,6,-61],[65,13,-57]]
   socket=[[63,12,-58],[67,15,-51],[69,16,-42],[71,15,-31],[73,13,-21],[76,10,-12],[79,7,-3]]
  arch(index,16,fold,width,depth,X)
  arch(index+112,10,[[22,17,17],[32,21,30],[45,23,42],[57,23,56],[68,21,69],[78,17,82],[fold[5][0]-6,12,92]],
       [8,11,12,12,11,10,8],[10,12,13,13,12,10,8],np.array([0.,1.,0.]))
  arch(index+182,10,pub,[7,9,9,9,9,8,6],[6,9,9,9,10,9,6],Z)
  arch(index+252,10,socket,[7,11,12,11,10,11,8],[7,10,10,9,9,10,8],X)
  ridge=np.linspace(pub[0],fold[0],7)
  ridge[:,2]+=np.array([0,6,10,12,10,5,0])
  ridge[:,1]-=np.array([0,3,5,6,4,1,0])
  arch(top,10,ridge,[8,9,9,9,10,11,8],[6,8,9,10,10,9,7],Z)
 if f:
  q=p[ids]
  q[:,2]+=10.*ease(abs(q[:,0]),42.,10.)*ease(q[:,2],H-15,H-38)
  p[ids]=q
 assert np.all(np.isin(np.flatnonzero(np.linalg.norm(p-base,axis=1)>.00001),ids))
 changes=Blueprint(s).fields(p[ids])
 for key in o.data.shape_keys.key_blocks:
  data=points(o,key.name)
  data[ids]=p[ids]+changes.get(key.name,0.)
  store_key(o,key.name,data)
 o.data.vertices.foreach_set('co',(p*.001).astype('f').ravel())
 o.data.update()
 return ids.tolist()

def author(s):
 arm=bpy.data.objects['Drive.'+s]
 paths=json.loads(arm['thigh'])
 assert 'anchors' not in paths
 skin,bone,o,support=[bpy.data.objects[n+s] for n in ('Skin','Structure','Muscle','Support')]
 paths['pelvic_ids']=pelvis(bone,s,frame(arm,1)[0])
 surface=tree(points(skin),tris(skin))
 base=points(o)
 coords=base.copy()
 shift=points(o,'Quadriceps')-base
 start=paths['Muscle'][0][2]
 legs=[]
 anchors=[]
 rim=[]
 for side in 'LR':
  _,_,lo,hi=next(k for k in json.loads(arm['knee'])['Structure'] if k[:2]==['Femur',side])
  t=tris(bone)
  inner=tree(points(bone),t[(t[:,0]>=lo)&(t[:,0]<hi)])
  leg=Thigh(s,side,arm,surface,inner)
  legs.append(leg)
  for name,which,a,b in paths['Muscle']:
   if which!=side:continue
   m=COUNTS[name]
   n=(b-a)//m
   for k in range(a,b):
    i,j=divmod(k-a,m)
    if name=='RF' and i==n-1:
     rim.append(k)
     continue
    coords[k],shift[k],phi=profile(leg,name,base[k],i,j,n)
    if j<m//2 and name in ('RF','VL','VM'):
     leg.drivers.append(((coords[k]-leg.h)@leg.v/(leg.v@leg.v),phi,k))
   if name=='RF':
    coords[a+20:a+30]+=leg.u*4.+leg.w*3.
   if name=='Add':
    ring=coords[a+2*m:a+3*m]
    ring[:]=.42*(ring-ring.mean(0))+leg.h+.236*leg.v-leg.u*30-leg.w*12
   if name=='VM':
    # The proximal medial head lies close to the shaft, deep to the
    # adductor origin. Keep it clear of the ramus through hip flexion.
    for j in range(a,a+3*m):
     i=(j-a)//m
     t=(coords[j]-leg.h)@leg.v/(leg.v@leg.v)
     origin=leg.h+t*leg.v
     local=coords[j]-origin
     factor=[.38,.57,.86][i]
     coords[j]=origin+leg.v*[.033,.018,.004][i]+local*(factor+(1.-factor)*20/np.linalg.norm(local))
     shift[j]*=factor
   if name in ['RF','Add']:
    attach(o,bone,leg,name,a,coords,anchors)
    shift[a:a+2*m]=0.
  o['ThighDrivers'+side]=json.dumps(leg.drivers,separators=(',',':'))
 fields=Blueprint(s).fields(coords[start:])
 new={}
 for key in o.data.shape_keys.key_blocks:
  data=points(o,key.name)
  old=data[rim].copy()
  data[start:]=coords[start:]+fields.get(key.name,0.)
  if key.name=='Quadriceps':data[start:]+=shift[start:]
  data[rim]=old
  for a in anchors:
   offset=a['first'];count=a['count']
   patch=points(bone,key.name if key.name in bone.data.shape_keys.key_blocks else 'Basis')[a['face']]
   data[offset:offset+count]=np.array(a['weights'])@patch+.12*np.array(a['normal'])
  new[key.name]=data
 for k,v in new.items():store_key(o,k,v)
 o.data.vertices.foreach_set('co',(coords*.001).astype('f').ravel())
 o.data.update()
 for leg in legs:leg.bind(o)
 for layer,first in [(skin,0),(support,paths['Support'][0][2])]:
  p=points(layer)
  val=points(layer,'Quadriceps')
  val[first:]=p[first:]+sum(leg.field(p[first:]) for leg in legs)
  if layer==support:
   # The anterior surface rolls across the coarser skin chord when the
   # quadriceps is enlarged. Preserve some clearance across both LODs.
   for i,leg in enumerate(legs):
    _,_,lo,hi=paths['Support'][i]
    exterior=slice((lo+hi)//2,hi)
    base=p[exterior]
    t=((base-leg.h)@leg.v)/(leg.v@leg.v)
    r=base-leg.h-t[:,None]*leg.v
    r/=np.linalg.norm(r,axis=1)[:,None]
    margin=2.8*ease(r@leg.w,.84,.96)*ease(t,.27,.34)*ease(t,.75,.59)
    # Retain a continuous outer shell. Move basis and all
    # edits together to avoid amplifying the opposite end of the slider.
    for key in layer.data.shape_keys.key_blocks:
     if key.name=='Quadriceps':continue
     fresh=points(layer,key.name)
     fresh[exterior]-=r*margin[:,None]
     store_key(layer,key.name,fresh)
    val[exterior]-=r*margin[:,None]
   layer.data.vertices.foreach_set('co',(points(layer)*.001).astype('f').ravel())
   layer.data.update()
  store_key(layer,'Quadriceps',val)
 paths['anchors']=anchors
 arm['thigh']=json.dumps(paths,separators=(',',':'))
 print(s,[(p['name'],p['side'],p['face']) for p in anchors])
if __name__=='__main__':
 dst=Path(sys.argv[-1]).resolve()
 assert dst.stem=='Adults' and not dst.exists()
 for sex in 'MF':author(sex)
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
