"""Shape the orbital and oral loops on the P2.13 adult masters, in mm relative to eye height."""
import bpy,sys
import numpy as np
from pathlib import Path
def original(s):
 o=bpy.data.objects['Skin'+s]
 me=o.data
 p=np.array([list(v.co) for v in me.vertices])[:,[0,2,1]]*1000
 p[:,2]*=-1
 p[:,1]-=bpy.data.objects["Drive."+s]['eye'][2]*1000
 nb=[set() for _ in p];around={}
 for e in me.edges:
  a,b=e.vertices
  nb[a].add(b);nb[b].add(a)
 for f in me.polygons:
  for key in f.edge_keys:around.setdefault(key,[]).append(list(f.vertices))
 def next_step(a,b):
  candidates=set(nb[b])-{a}
  for face in around[tuple(sorted([a,b]))]:
   candidates-=set(face)
  return list(candidates)
 def ring(a,b):
  arr=[a,b]
  for k in range(105):
   cand=next_step(*arr[-2:])
   if len(cand)!=1:return arr
   c=cand[0]
   if c==a:return arr
   arr.append(c)
  return arr
 return p,nb,ring,around
def adjacent(loop,starting,around):
 new=[starting]
 for i in range(len(loop)-1):
  a,b=loop[i:i+2]
  faces=around[tuple(sorted([a,b]))]
  hit=[f for f in faces if new[-1] in f]
  if len(hit)!=1 or len(hit[0])!=4:break
  new.append(next(v for v in hit[0] if v not in (a,b,new[-1])))
 return new
def rings(p,nb,ring,around,seq,start):
 loop=ring(*start)
 yield loop
 for i in seq:
  loop=adjacent(loop,i,around)
  yield loop

def flood(start,boundary,nb):
 seen=set(boundary);q=[start];res=[]
 while q:
  i=q.pop()
  if i not in seen:
   res.append(i);seen.add(i);q+=list(nb[i])
 return np.asarray(res)
def smooth(u):
 u=np.clip(u,0.,1.)
 return u*u*(3-2*u)
def spherical(xy,ctr,r):
 d=xy-ctr[:2]
 return ctr[2]+np.sqrt(np.maximum(.001,r*r-(d*d).sum(-1)))
def make_lids(p,nb,ring,around,s):
 male=s=='M'
 ctr=np.array([37.6 if male else 40.,-2.,73.5 if male else 69.0])
 rad=29. if male else 29.25
 a=[p,nb,ring,around]
 exterior=np.array(list(rings(*a,[647,328,685,588,364,383],(327,626))))
 inside=np.array(list(rings(*a,[2006,1381,1461,1415,1504],(1347,1375))))
 cap=flood(1985,inside[-1],nb)
 assert len(cap)==63
 zone=np.unique(np.concatenate([inside.ravel(),exterior[:-2].ravel(),cap]))
 # Continue a spherical socket behind the palpebral opening.
 phase=(np.arange(36)-9)*(-np.pi/18.)
 normals=np.column_stack((np.cos(phase),np.sin(phase)))
 disc=np.zeros((len(p),2));disc[inside[-1]]=normals
 for _ in range(120):
  for i in cap:disc[i]=disc[list(nb[i])].mean(0)
 def ring_at(angles):
  return ctr+(rad+1.6)*np.column_stack((normals*np.sin(angles),np.full(36,np.cos(angles))))
 def curl(xyz,radius):
  return spherical(xyz[:,:2],ctr,radius)
 def blink(t,adjust=0.):
  q=p.copy()
  # Flatten the seam towards the lower lid; preserve inner and outer canthi.
  ix=np.arange(36)
  top=(ix<=9)|(ix>=28)
  d=np.where(ix>9,ix-36,ix)
  phase_u=np.where(top,(d+8)/17.,(28-ix)/19.)
  envelope=np.sin(phase_u*np.pi)
  x0=p[exterior[0],0]
  left=x0[28];right=x0[9]
  alpha=np.clip((x0-left)/(right-left),0.,1.)
  base_line=-5.2+alpha*1.7-5.8*4*alpha*(1-alpha)
  lid_y=p[exterior[0],1]
  for i,(row,fall) in enumerate(zip(exterior,[1.,.76,.47,.18,.047,0.,0.])):
   start=p[row]
   q[row,0]=start[:,0]+fall*(-np.where(top,.20,.50)*t*envelope)
   q[row,1]=start[:,1]+fall*((base_line+np.where(top,.22,-.22)*np.maximum(.72,envelope)-lid_y)*t+np.where(top,2.7,-1.45)*adjust*(1.-t)*envelope)
   if i==0:q[row,2]=curl(q[row],rad+3.32)
   elif i<=4:
    arc=curl(q[row],[0,3.3,2.8,2.6,2.3][i]+rad)
    q[row,2]=np.maximum(start[:,2]+fall*t*envelope,arc)
  ids=inside[0]
  q[ids,:2]=q[exterior[0],:2]*.976+ctr[:2]*.024
  q[ids,1]+=np.where(top,1.0,-1.0)*envelope
  q[ids,2]=curl(q[ids],rad+1.7)
  rim=q[ids]-ctr
  # Spherical interpolation instead of flat chords through the globe.
  rim/=np.linalg.norm(rim,axis=1)[:,None]
  end=(ring_at(1.41)-ctr)/(rad+1.6)
  theta=np.arccos(np.clip((end*rim).sum(1),-.9999,.9999))[:,None]
  for k in [1,2,3]:
   f=k/3
   ray=(np.sin((1-f)*theta)*rim+np.sin(f*theta)*end)/np.sin(theta)
   q[inside[k]]=ctr+ray*(rad+2.0)
  for k,a in enumerate([1.83,2.25],4):q[inside[k]]=ring_at(a)
  uv=disc[cap]
  theta=(np.pi-2.25)*np.linalg.norm(uv,axis=1)
  q[cap,:2]=ctr[:2]+(rad+1.6)*uv*(np.sinc(theta/np.pi)*(np.pi-2.25))[:,None]
  q[cap,2]=ctr[2]-(rad+1.6)*np.cos(theta)
  return q
 return blink,zone,exterior,inside,ctr,rad

def make_lips(p,nb,ring,around,s):
 male=s=='M'
 a=[p,nb,ring,around]
 ext=np.array(list(rings(*a,[779,783,781,773],(776,239))))
 ins=np.array(list(rings(*a,[1832,1846,1861,1808,1809,1820],(807,727))))
 recess=flood(807,ext[0],nb)
 assert len(recess)==651
 ix=np.arange(28)
 upper=(ix<=7)|(ix>=21)
 line=np.cos(ix*np.pi/14)
 # Split previously folded upper and lower lip margins, preserving commissures.
 q=p.copy()
 seam=ext[0]
 gap=abs(line)
 base=(-78.8 if male else -74.8)+(-1.12 if male else 1.4)*(1-gap)-.45*np.sin(ix*np.pi/7)**2
 for row,sep in [(ext[0],.23),(ins[0],1.08)]:
  q[row,1]=base+sep*line
  z=p[row,2].copy()
  q[row,2]=.5*(z+z[(14-ix)%28])
  x=p[row,0].copy();q[row,0]=.5*(x+x[(14-ix)%28])
 for row in [ext[1]]:
  q[row,1]=base+np.where(upper,1,-1)*np.maximum(1.62*gap,np.where(upper,p[row,1]-base,base-p[row,1]))
 q[ins[1],1]=base+4.35*line
 q[ext[1,[7,21]],1]=base[[7,21]]
 # A sliding hinge in the local sagittal plane, with separate skin mobility.
 axis=np.array([0.,-17. if male else -14.,-9. if male else -6.])
 angle=.158 if male else .17
 advance=np.array([0.,-1.6,3.])
 cut=-79. if male else -75.
 x,y,z=q.T
 m=smooth((cut+12-y)/24.)*smooth((y+190)/59.)*smooth((z+32)/92.)
 m*=1.-.42*smooth((abs(x)-27)/49.)
 for layer in [ext,ins]:
  for row in layer:
   m[row]=.44-.50*line
 m=np.clip(m,0,1)
 moved=q-axis
 c=np.cos(angle);h=np.sin(angle)
 opened=moved@np.array([[1,0,0],[0,c,h],[0,-h,c]])+axis+advance
 posed=q+(opened-q)*m[:,None]
 return q,posed,ext,ins,recess,axis
def create(s):
 p,nb,ring,around=original(s)
 eye,ids,ext,inside,ctr,rad=make_lids(p,nb,ring,around,s)
 q,opened,lips,inner,recess,axis=make_lips(p,nb,ring,around,s)
 mirror=[]
 for i in ids:
  d=np.linalg.norm(p-p[i]*[-1,1,1],axis=1)
  assert d.min()<.02
  mirror.append(np.argmin(d))
 def symmetric(v):
  out=q.copy()
  out[ids]=v[ids];out[mirror]=v[ids]*[-1,1,1]
  return out
 base=symmetric(eye(0))
 full=symmetric(eye(1))
 half=symmetric(eye(.5))
 blink=full-base
 opened[ids]=base[ids];opened[mirror]=base[mirror]
 lid=symmetric(eye(0,1))-base
 return base,blink,half-base,opened-base,lid,(ids,mirror,ext,inside,ctr,rad,lips,inner,recess,axis)
def bind_mandible(arm,o,q,axis,point,s,jaw):
 # Recover the authoring mask from the preview shape and the measured hinge.
 angle=float(np.deg2rad(arm['degrees']))
 c=np.cos(angle);h=np.sin(angle)
 moved=(q-axis)@np.array([[1,0,0],[0,c,h],[0,-h,c]])+axis+[0,-1.6,3.]
 delta=moved-q
 weight=np.clip((delta*jaw).sum(1)/np.maximum(.000001,(delta*delta).sum(1)),0,1)
 # Transition under the chin. Front chin vertices should follow the head when turning.
 x,y,z=q.T
 chin=smooth((z-30.)/57.)*smooth((-y-32.)/40.)*smooth((y+168.)/24.)
 chin=np.maximum(chin,smooth((z-26.)/53.)*smooth((y+128.)/30.)*smooth((-y-22.)/22.))
 arm.hide_set(False)
 bpy.context.view_layer.objects.active=arm
 arm.select_set(True)
 bpy.ops.object.mode_set(mode='EDIT')
 joint=arm.data.edit_bones.new('Mandible')
 joint.parent=arm.data.edit_bones['Head']
 joint.head=point(axis)
 joint.tail=point([0.,-115. if s=='M' else -104.,106.])
 bpy.ops.object.mode_set(mode='OBJECT')
 group=o.vertex_groups.new(name="Mandible")
 for i in np.flatnonzero((weight>1e-6)|(chin>1e-6)):
  i=int(i)
  for g in list(o.data.vertices[i].groups):
   o.vertex_groups[g.group].add([i],float(g.weight*(1.-weight[i])*(1.-chin[i])),'REPLACE')
  o.vertex_groups['Head'].add([i],float((1.-weight[i])*chin[i]),'ADD')
  if weight[i]>1e-6:group.add([i],float(weight[i]),'REPLACE')
def identity(k,delta,base,eye,rad,ids,mirror):
 x,y,z=base.T
 a=np.abs(x)
 front=smooth((z-47)/41.)
 def gauss(x,u,w):return np.exp(-.5*((x-u)/w)**2)
 if k=='Ear':
  delta[:]=0.
  delta[:,0]=np.sign(x)*np.maximum(0.,a-83.)*.285*gauss(y,-14,36)*smooth((y+110.)/47.)*smooth((51.-y)/32.)
 if k=='Age':
  delta[:]=0.;w=gauss(y,-67,40)*front
  delta[:,1]=-5*w;delta[:,2]=3*w
 if k=='Brow':
  delta[:]=0.;w=gauss(y,34,13)*gauss(a,39,30)*front
  delta[:,1]=6*w;delta[:,2]=2.2*w
 if k=='Jaw':
  delta[:]=0.;w=smooth((-y-54)/52)*smooth((y+161)/53)*smooth((z-32)/51)
  delta[:,0]=8*np.tanh(x/27)*w;delta[:,2]=4.5*w
 if k=='Cheek':
  delta[:]=0.;w=gauss(y,-46,26)*gauss(a,70,34)*smooth((z-16)/46.)
  delta[:,0]=9*np.tanh(x/34)*w;delta[:,2]=3.5*w
 if k=='Lip':
  delta[:]=0.;w=gauss(y,-77,22)*gauss(x,0,32)*smooth((z-65)/30)
  delta[:,0]=x*.22*w;delta[:,2]=w*1.75
 if k in ['Cheek','Age','Jaw','Brow','Nose','Lip']:
  # Separate the orbital interior from skin sliding on the cheek and brow.
  dist=np.linalg.norm(np.stack([a-eye[0],y-eye[1],z-eye[2]],axis=1),axis=1)
  delta*=smooth((dist-rad-3.)/19.)[:,None]
  delta[ids]=0.;delta[mirror]=0.
 return delta
def apply(s):
 o=bpy.data.objects['Skin'+s]
 me=o.data
 arm=bpy.data.objects['Drive.'+s]
 offset=arm['eye'][2]*1000
 v0=original(s)[0]
 base,blink,half,jaw,lid,extras=create(s)
 ids,mirror,ext,inside,ctr,rad,lips,inner,recess,axis=extras
 old=me.shape_keys.key_blocks
 assert 'HalfBlink' not in old,'Apply to the reviewed P2.13 input, not a patched mesh.'
 def coords(a):
  x=a[:,[0,2,1]].copy()
  x[:,1]*=-1
  x[:,2]+=offset
  return (x*.001).astype('f').ravel()
 def point(arr):
  return [float(arr[0]*.001),float(-arr[2]*.001),float((arr[1]+offset)*.001)]
 # Preserve all pre-existing non-expression controls, in neutral space.
 for k in list(old):
  a=np.array([list(p.co) for p in k.data])[:,[0,2,1]]*1000
  a[:,2]*=-1;a[:,1]-=offset
  delta=a-v0
  if k.name=='Basis':delta=base*0.
  if k.name=='Blink':delta=blink
  elif k.name=='Lid':delta=lid
  elif k.name=='Open':delta=jaw
  else:
   delta=identity(k.name,delta,base,ctr,rad,ids,mirror)
  k.data.foreach_set('co',coords(base+delta))
 o.shape_key_add(name='HalfBlink',from_mix=False).data.foreach_set('co',coords(base+half))
 me.vertices.foreach_set('co',coords(base))
 me.update()
 paint=np.ones((len(base),4),np.float32)
 paint[recess,:3]=[.27,.107,.142]
 paint[inner[0],:3]=[.39,.16,.18]
 for row,c in zip(lips,[[.62,.36,.34],[.91,.68,.65],[.98,.83,.80],[1,.96,.94]]):
  paint[row,:3]=c
 paint[inside.ravel(),:3]=[.46,.24,.20]
 for k,row in enumerate(ext[:2]):
  for index,v in enumerate(row):
   top=index<=9 or index>=28
   paint[v,:3]=([.32,.21,.18] if top else [.88,.70,.67]) if k==0 else ([.85,.64,.52] if top else [1.,.90,.86])
 paint[mirror]=paint[ids]
 me.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='POINT').data.foreach_set('color',paint.ravel())
 preserve=np.zeros(len(base),bool)
 preserve[ids]=preserve[mirror]=True
 preserve[np.concatenate((lips.ravel(),inner.ravel()))]=True
 me.attributes.new(name='ProtectedFace',type='BOOLEAN',domain='POINT').data.foreach_set('value',preserve)
 relation=dict(zip(ids,mirror))
 track=list(ext[0])+[relation[i] for i in ext[0]]+list(lips[0])+[802]
 arm['landmarks']=[int(n) for n in track]
 arm['socket']=point(ctr)
 arm['radius']=float(rad*.001)
 arm['hinge']=point(axis)
 arm['degrees']=float(np.rad2deg(.158 if s=='M' else .17))
 bind_mandible(arm,o,base,axis,point,s,jaw)
 # Preview spheres stay in authoring space. Runtime uses only the calibrated center and radius.
 for sign in [-1,1]:
  center=point(ctr);center[0]*=sign
  bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,radius=rad*.001)
  eye=bpy.context.object
  eye.name='Globe.'+s+('.L' if sign==1 else '.R')
  eye.location=o.location.copy()
  for vertex in eye.data.vertices:
   for i in range(3):vertex.co[i]+=center[i]
  eye.vertex_groups.new(name='Head').add(list(range(len(eye.data.vertices))),1.,'REPLACE')
  eye.modifiers.new('Head','ARMATURE').object=arm
 print(s,len(ids),len(recess),'globe',point(ctr),'hinge',point(axis))
if __name__=='__main__':
 for tag in 'MF':apply(tag)
 dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
 assert not dest.exists()
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
