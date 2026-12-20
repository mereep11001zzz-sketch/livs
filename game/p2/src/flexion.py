"""Local corrective fields on the final game cage, independently per LOD.
All coordinates in mm, positive Z points forward. No reference mesh sampling.
"""
import numpy as np
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from knee_form import smooth

def relax(v,q,rel,tri):
 # Project excessive folds and edge strain together, locally in posed mm.
 y,z=rel.T[1:]
 control=smooth(124.,68.,abs(y))*np.maximum(smooth(6.,-32.,z),smooth(12.,34.,abs(rel[:,0])))
 local=tri[(control[tri]>0.).any(1)]
 ids,t=np.unique(local,return_inverse=True)
 t=t.reshape(-1,3)
 links={}
 pairs=[]
 for i,(a,b,c) in enumerate(t):
  for u,h in ((a,b),(b,c),(c,a)):
   if (h,u)in links:pairs.append((links[h,u],i))
   links[u,h]=i
 x,y,z=t.T
 a,b=np.array([k for k in links if k[0]<k[1]]).T
 left,right=np.array(pairs).T
 l=np.linalg.norm(v[ids[a]]-v[ids[b]],axis=1)
 n=len(ids)
 def dot(d,e):return np.sum(d*e,axis=1)
 def gather(index,m,nn=n):
  return np.stack([np.bincount(index,weights=col,minlength=nn)for col in m.T],axis=1)
 orig=q[ids]
 pos=orig.copy()
 mobility=control[ids,None]
 for j in range(140):
  p=pos[y]-pos[x];r=pos[z]-pos[x]
  cross=np.cross(p,r)
  mag=np.linalg.norm(cross,axis=1)
  assert mag.min()>1.e-7
  normals=cross/mag[:,None]
  score=dot(normals[left],normals[right])
  active=score<0.87
  h,k=left[active],right[active]
  err=(0.87-score[active])[:,None]
  g=gather(h,normals[k]*err,len(t))+gather(k,normals[h]*err,len(t))
  d=(g-normals*dot(g,normals)[:,None])/mag[:,None]
  u=np.cross(r,d);w=np.cross(d,p)
  bend=gather(y,u)+gather(z,w)-gather(x,u+w)
  diff=pos[a]-pos[b]
  ratio=np.linalg.norm(diff,axis=1)/l
  strength=np.clip(ratio,0.85,1.23)-ratio
  force=diff*(strength/np.maximum(1.e-6,ratio))[:,None]
  step=5*bend+0.16*(gather(a,force)-gather(b,force))-.008*(pos-orig)
  pos+=step*mobility*np.minimum(1.,.30/np.maximum(1e-8,np.linalg.norm(step,axis=1)))[:,None]
 q[ids]=pos

def targets(meta,v,tri,bone,w,old,male):
 names=[n for n,p,q in meta['bones']]
 center=np.array(meta['bones'][names.index('ShinL')][2])*1000.
 rel=v-center
 rel[v[:,0]<0,0]+=2*center[0]
 x,y,z=rel.T
 domain=abs(y)<166.
 a,b=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]).T
 a,b=np.stack([a,b])[:,domain[a]]
 length=np.linalg.norm(v[a]-v[b],axis=1)
 def pose(t):
  turn=np.array([1 if n[:-1]=='Shin' else .5 if n[:-1]=='Wrap' else 0. for n in names])*1.48*t
  c,s=(np.sum(arr[bone]*w,axis=1) for arr in (np.cos(turn),np.sin(turn)))
  base=old*smooth(163.,125.,abs(y))[:,None]*t
  u=rel+base
  start=u.copy()
  start[:,1]=c*u[:,1]-s*u[:,2]
  start[:,2]=s*u[:,1]+c*u[:,2]
  q=start.copy()
  protect=smooth(16.,-19.,z)
  back=smooth(-34.,-55.,z)*smooth(80.,42.,abs(y))*(1.1 if t<1. else 0.24*smooth(4.,22.,y))
  limit=smooth(157.,109.,abs(y))*(back+1.6*(1.-protect))
  # Allow sliding along the anterior surface. Restrict inward travel
  # toward the patella and its distal ligament.
  angle=.74*t
  front=np.array([0.,-np.sin(angle),np.cos(angle)])
  radial_limit=4.-3.25*smooth(4.,28.,z)
  from numpy import bincount
  # Smooth the high-frequency skin corrugations in posed coordinates.
  inv=(12./np.maximum(2.,length))**0.72
  count=np.maximum(1.e-5,bincount(a,weights=inv,minlength=len(v)))
  ease=smooth(125.,58.,abs(y))*smooth(10.,-38.,z)
  for _ in range(5):
   diff=q[b]-q[a]
   lap=np.array([bincount(a,weights=d*inv,minlength=len(q))/count for d in diff.T]).T
   q+=ease[:,None]*.4*lap
  q-=front*(ease*t*2.2)[:,None]
  origin=start
  start=q.copy()
  limit+=ease*2.5
  for j in range(48):
   d=q[a]-q[b]
   ratio=np.maximum(np.linalg.norm(d,axis=1)/length,.001)
   weight=1.+3.*(np.maximum(.81-ratio,ratio-1.24).clip(0,.3)/.3)
   f=weight*(1./ratio-1.)
   count=np.maximum(1.,np.bincount(a,weights=weight,minlength=len(q)))
   for i in range(3):
    q[:,i]+=.61*np.bincount(a,weights=f*d[:,i],minlength=len(q))/count
   if j%2==1:
    diff=q[b]-q[a]
    lap=np.array([bincount(a,weights=d*inv,minlength=len(q))/count for d in diff.T]).T
    q+=ease[:,None]*0.088*lap
   gap=q-start
   gap+=front*np.maximum(0.,-radial_limit-gap@front)[:,None]
   q=start+gap*np.minimum(.988,limit/np.maximum(np.linalg.norm(gap,axis=1),1.e-9))[:,None]
  # Limit the extra solve to the M and MX meshes, where the folded
  # patch was observed. The F and FX cages keep their existing fields.
  if male:relax(v,q,rel,tri)
  gap=q-origin
  den=np.maximum(c*c+s*s,.1)
  out=gap.copy()
  out[:,1]=(c*gap[:,1]+s*gap[:,2])/den
  out[:,2]=(c*gap[:,2]-s*gap[:,1])/den
  # Preserve posterior clearance, and distribute the pull above the patella
  # over the distal third of the thigh instead of just the flexion crease.
  # The F cage needs more clearance between the distal femur and the crease.
  out[:,2]-=(.9 if meta['knee']['height']<.017 else 0.)*t*t*smooth(-27.,-46.,z)*smooth(109.,43.,abs(y))
  out[:,1]-=2*t*smooth(14.,40.,z)*smooth(0,70,y)*smooth(153.,77.,y)
  return base+out
 upper=pose(1.)
 mid=pose(.5)
 return old*smooth(125.,163.,abs(y))[:,None],upper,mid-.5*upper

def append(path):
 """Split the paired squat into a hip key plus two local fields per leg."""
 import io,struct,json
 raw=io.BytesIO(path.read_bytes())
 out=io.BytesIO()
 def read():return raw.read(struct.unpack('<I',raw.read(4))[0])
 def write(buf):
  out.write(struct.pack('<I',len(buf)))
  out.write(buf)
 def vec(data,dtype='<f'):return np.frombuffer(data,dtype)
 def vector(data):return vec(data).reshape(-1,3).astype(float)
 header=read()
 meta=json.loads(header)
 assert 'knee' in meta
 write(header)
 for lod in (0,1):
  blocks=[read() for i in range(5)]
  for buf in blocks:write(buf)
  v=vector(blocks[0])*1000.
  ix=vec(blocks[2],'<i').reshape(-1,4)
  w=vec(blocks[3]).reshape(-1,4).astype(float)
  faces=vec(blocks[4],'<i').reshape(-1,3)
  fields={name:(read(),read())for name in json.loads(read())}
  assert 'FlexL' not in fields
  ids,offsets=fields['Squat']
  old=np.zeros_like(v)
  old[vec(ids,'<i')]=vector(offsets)*1000.
  hip,full,mid=targets(meta,v,faces,ix,w,old,path.stem in ('M','MX'))
  def field(q,tolerance):
   ids=np.flatnonzero(np.linalg.norm(q,axis=1)>tolerance)
   return ids.astype('<i').tobytes(),q[ids].astype('<f').tobytes()
  fields['Squat']=field(hip*.001,1e-6)
  def normals(p):
   a,b,c=faces.T
   n=np.cross(p[c]-p[a],p[b]-p[a])
   total=np.zeros_like(p)
   for i in (a,b,c):np.add.at(total,i,n)
   return total/np.maximum(1e-10,np.linalg.norm(total,axis=1)[:,None])
  rest=normals(v)
  end=normals(v+full)-rest
  middle=normals(v+mid+.5*full)-rest-.5*end
  for side,d in [('L',1),('R',-1)]:
   mask=(v[:,0]*d>0)[:,None]
   for name,delta,n in [('Flex',full,end),('Fold',mid,middle)]:
    fields[name+side]=field(delta*mask*.001,1e-7)
    fields[name+side+'Normal']=field(n*mask,1e-5)
  write(json.dumps(list(fields)).encode())
  for ids,offsets in fields.values():
   write(ids)
   write(offsets)
 out.write(raw.read())
 path.write_bytes(out.getvalue())

if __name__=='__main__':
 import sys
 from pathlib import Path
 for tag in ['M','F','MX','FX']:append(Path(sys.argv[-1])/(tag+'.bin'))
