"""Independent numpy vectorized geometric observer of the D fixture.
Computes radius/FOV, floor union ray occlusion, oriented shapes, conservative
sphere occupancy from registered fixture and *prior authoritative* dynamic poses.
This is not true human vision, and engine/D physical trace remains primary.
"""
import math,pathlib
import numpy as np
ACTOR_Y=700.;RADIUS=175.1;VISION=1200.;SEAM=5000.
def fixture(path):
 lines=[line.split() for line in pathlib.Path(path).read_text().splitlines()]
 origin=next(x for x in lines if x[0]=='LAYOUT')
 ox,_,oz=map(int,origin[-3:]);bounds=next(x for x in lines if x[0]=='ROOM')
 x0,z0,x1,z1=map(int,bounds[1:]);room=(x0-ox,z0-oz,x1-ox,z1-oz)
 parts=[]
 for t in lines:
  if t[0]=='PART' and t[-1]=='SOLID':
   lo=np.array(list(map(float,t[2:5])));hi=np.array(list(map(float,t[5:8])));lo[0]+=SEAM;hi[0]+=SEAM
   parts.append((lo,hi))
 return room,parts
def slab(eye,points,lo,hi):
 # Intersection of per-axis parameter intervals, clipped to the ray segment.
 delta=points-eye;n=points.shape[0]
 lower=np.zeros(n);upper=np.ones(n);hit=np.ones(n,dtype=bool)
 for i in range(3):
  d=delta[:,i];parallel=np.abs(d)<1.e-12
  if eye[i]<lo[i] or eye[i]>hi[i]:hit[parallel]=False
  good=~parallel
  a=(lo[i]-eye[i])/d[good];b=(hi[i]-eye[i])/d[good]
  lower[good]=np.maximum(lower[good],np.minimum(a,b));upper[good]=np.minimum(upper[good],np.maximum(a,b))
 return lower,upper,hit&(lower<=upper)
def transform_door(vec,n,angle):
 c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle));out=vec.copy();x=vec[...,0]-3000*n;z=vec[...,2];out[...,0]=c*x-s*z;out[...,2]=s*x+c*z;return out
def transform_body(vec,pose):
 p=np.asarray(pose[:3]);q=-np.asarray(pose[3:6]);w=pose[6];v=vec-p;t=2*np.cross(q,v);return v+w*t+np.cross(q,t)
def box_contact(points,lo,hi):
 sep=np.maximum(0,np.maximum(lo-points,points-hi));return np.sum(sep*sep,axis=1)<=(RADIUS+1e-8)**2
def observe(meta,fixture_data,prior,observer,heading):
 w,d=meta['width'],meta['depth'];ox,oz=meta['origin_x'],meta['origin_z'];res=meta['resolution_mm']
 room,parts=fixture_data
 xx,zz=np.meshgrid(np.arange(w)*res+ox,np.arange(d)*res+oz)
 dx=xx.ravel()-observer[0];dz=zz.ravel()-observer[2];distance=np.hypot(dx,dz)
 candidate=(distance<=VISION)&(dx*heading[0]+dz*heading[1]>=0)
 ids=np.flatnonzero(candidate);ds=distance[ids];p=np.column_stack((xx.ravel()[ids],np.full(len(ids),ACTOR_Y),zz.ravel()[ids])).astype(float)
 eye=np.array(observer,dtype=float);limit=np.maximum(0,1-25/np.maximum(ds,1e-30))
 # Old floor rectangle and joined imported room form a union.
 old=slab(eye,p,np.array([-1500,-100000,-2000]),np.array([SEAM,100000,2500]))
 new=slab(eye,p,np.array([SEAM,-100000,room[1]]),np.array([SEAM+room[2],100000,room[3]]))
 covered=np.full(len(p),-1.)
 for a in (old,new):
  use=a[2]&(a[0]<=1e-12);covered[use]=np.maximum(covered[use],a[1][use])
 for a in (old,new):
  use=a[2]&(a[0]<=covered+1e-12);covered[use]=np.maximum(covered[use],a[1][use])
 visible=(covered>=limit-1e-12)
 # Conservative sphere occupancy inside joined floor. Contact has nothing to do with visibility.
 blocked=(p[:,0]-RADIUS< -1500)|(p[:,0]+RADIUS>SEAM+room[2])|((p[:,0]-RADIUS<SEAM)&((p[:,2]-RADIUS< -2000)|(p[:,2]+RADIUS>2500)))|((p[:,0]+RADIUS>SEAM)&((p[:,2]-RADIUS<room[1])|(p[:,2]+RADIUS>room[3])))
 def hide(eye_local,point_local,lo,hi):
  a,b,hit=slab(eye_local,point_local,lo,hi)
  return hit&(a<limit-1e-12)
 for n,k in enumerate(('A','B')):
  angle=prior[k]['angle'];ep=transform_door(eye,n,angle);pp=transform_door(p,n,angle);lo=np.array([0,0,-20]);hi=np.array([950,2050,20])
  visible &= ~hide(ep,pp,lo,hi)
  blocked |= box_contact(pp,lo,hi)
 for lo,hi in parts:
  if lo[1]<=ACTOR_Y<=hi[1]:visible &= ~hide(eye,p,lo,hi)
  blocked |= box_contact(p,lo,hi)
 for j,body in enumerate(prior['bodies']):
  if j==2:continue # same physical Liv is observer, no self occlusion
  pose=body['pose'];ep=transform_body(eye,pose);pp=transform_body(p,pose)
  size=np.array([150,700,150] if j==2 else [250,400,250])
  visible &= ~hide(ep,pp,-size,size)
  if j==2:
   dy=np.maximum(0,np.abs(pp[:,1])-550.)
   blocked |= pp[:,0]**2+dy**2+pp[:,2]**2<=(RADIUS+150+1e-8)**2
  else:blocked |= box_contact(pp,-size,size)
 visible|=ds<1e-9
 out=np.full(w*d,2,dtype=np.uint8);out[ids[visible]]=blocked[visible].astype(np.uint8)
 # Current physically occupied nearest lattice cell is an explicit self observation.
 ix=int(math.floor(observer[0]/50+.5) if observer[0]>=0 else math.ceil(observer[0]/50-.5))*50
 iz=int(math.floor(observer[2]/50+.5) if observer[2]>=0 else math.ceil(observer[2]/50-.5))*50
 i=((iz-oz)//res)*w+(ix-ox)//res
 out[i]=0
 return out, int(np.sum(~visible)), int(len(ids))
