"""Offline hip corrective. Work on actual game triangles in millimetres."""
import numpy as np

def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0.,1.)
 return t*t*(3.-2.*t)
def dot(a,b):return np.sum(a*b,axis=1)
def length(a):return np.sqrt(dot(a,a))
def gather(i,p,n):
 return np.stack([np.bincount(i,weights=f,minlength=n) for f in p.T],axis=1)
def matrices(meta,ids,weight,bend,side=""):
 # Hip patch only. Use the fixed-feet rotation targets in pelvis space.
 # Validate actual IK motion separately with the captured skin.
 r=[];t=[];mapping={}
 for i,(n,parent,q) in enumerate(meta['bones']):
  mapping[n]=i
  angle=(-.78 if n in ('ThighL','ThighR') else .27 if n=='Spine' else 0.)*bend
  if side:angle=-.55 if n=="Thigh"+side else 0.
  c,s=np.cos(angle),np.sin(angle)
  m=np.array([[1,0,0],[0,c,-s],[0,s,c]])
  a=r[mapping[parent]] if parent else np.eye(3)
  b=t[mapping[parent]] if parent else np.zeros(3)
  r.append(a@m)
  t.append(b+(a-r[-1])@(np.array(q)*1000))
 R=(np.array(r)[ids]*weight[:,:,None,None]).sum(axis=1)
 T=(np.array(t)[ids]*weight[:,:,None]).sum(axis=1)
 return R,T
def apply(r,p):
 return np.einsum('ijk,ik->ij',r,p)

def relax(meta,rest,faces,posed,iterations=380):
 hip=next(np.array(q)*1000 for n,p,q in meta['bones'] if n=='ThighL')
 rel=rest-hip
 x,y,z=rest[:,0],rel[:,1],rest[:,2]
 strength=smooth(199,132,-y)*smooth(130,62,y)*smooth(213,165,abs(x))
 region=faces[strength[faces].max(axis=1)>0]
 ids,t=np.unique(region,return_inverse=True)
 t=t.reshape(-1,3)
 n=len(ids)
 xx,yy,zz=t.T
 edges=t[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
 keys=edges.min(1)*n+edges.max(1)
 order=keys.argsort()
 a,b=edges[order[np.r_[True,np.diff(keys[order])!=0]]].T
 both=np.flatnonzero(np.diff(keys[order])==0)
 left,right=(order[np.stack([both,both+1])]//3)
 v=rest[ids]
 size=length(v[a]-v[b])
 def vectors(q):
  p=q[yy]-q[xx];r=q[zz]-q[xx]
  cross=np.cross(p,r)
  area=np.maximum(length(cross),1.e-8)
  return p,r,cross/area[:,None],area
 _,_,base,areas=vectors(v)
 before=dot(base[left],base[right])
 target=np.clip(before-.07,.52,.94)
 # Do not unfold the natural crease at the midline into a flat sheet.
 target=np.where(before<.2,before-.01,target)
 mobility=strength[ids,None]
 crest=(smooth(40.,77.,abs(x))*smooth(-9.,24.,y)*smooth(167.,115.,y)*smooth(25.,54.,z))[ids,None]
 outward=np.column_stack((np.sign(x)*.42,np.full(len(x),-.26),np.ones(len(x))))[ids]
 outward/=length(outward)[:,None]
 sling=(smooth(30.,6.,abs(x))*smooth(4.,24.,z)*smooth(-12.,-38.,y)*smooth(-100.,-60.,y))[ids,None]
 start=posed[ids]
 q=start.copy()
 # Smooth the signed surface deviation over the whole flexion zone.
 front=smooth(20.,65.,v[:,2])*smooth(115.,35.,abs(v[:,1]-hip[1]))
 mass=gather(xx,base,n)+gather(yy,base,n)+gather(zz,base,n)
 mass/=np.maximum(length(mass),1.e-8)[:,None]
 inv=1./np.maximum(2.,size)
 total=np.maximum(1.e-7,np.bincount(a,weights=inv,minlength=n)+np.bincount(b,weights=inv,minlength=n))
 def average(p):
  diff=(p[b]-p[a])*inv[:,None]
  return (gather(a,diff,n)-gather(b,diff,n))/total[:,None]
 detail=dot(mass,average(v))
 for j in range(iterations):
  weight=smooth(.32,.67,j/iterations)
  p,r,normal,area=vectors(q)
  score=dot(normal[left],normal[right])
  desired=np.minimum(target,.8+.14*weight)
  active=score<desired
  i,k=left[active],right[active]
  err=(desired[active]-score[active])[:,None]
  g=gather(i,normal[k]*err,len(t))+gather(k,normal[i]*err,len(t))
  derivative=(g-normal*dot(normal,g)[:,None])/area[:,None]
  # Penalize relative area loss as well as excessive dihedral angles.
  cover=np.clip(area/areas,.8,1.30)-area/areas
  cover+=3.*np.maximum(.69-area/areas,0.)
  derivative=(12.+40.*weight)*derivative+normal*(cover/np.sqrt(areas))[:,None]*1.42
  u=np.cross(r,derivative);w=np.cross(derivative,p)
  force=gather(yy,u,n)+gather(zz,w,n)-gather(xx,u+w,n)
  diff=q[a]-q[b]
  ratio=length(diff)/np.maximum(1.e-8,size)
  pull=diff*((np.clip(ratio,.87,1.17)-ratio)/np.maximum(ratio,1.e-8))[:,None]
  force+=.095*(gather(a,pull,n)-gather(b,pull,n))
  direction=gather(xx,normal,n)+gather(yy,normal,n)+gather(zz,normal,n)
  direction/=np.maximum(length(direction),1.e-8)[:,None]
  force+=.11*weight*direction*((dot(direction,average(q))-detail)*front)[:,None]
  force-=.008*(q-start)
  q+=force*mobility*np.minimum(1.,.38/np.maximum(length(force),1.e-8))[:,None]*(1.-.65*(j/iterations)**4)
  # Keep the anterior iliac margin clear, including the coarse chords.
  inward=dot(start-q,outward)
  q+=outward*crest*np.maximum(inward-.45,0.)[:,None]
  q[:,1:]+=sling*np.maximum(start[:,1:]-q[:,1:]-.4,0.)
  # Preserve at least the original medial separation near the midline.
  sign=np.sign(v[:,0])
  floor=np.minimum(np.abs(start[:,0]),9.)
  q[:,0]=np.where(abs(v[:,0])<.01,start[:,0],sign*np.maximum(sign*q[:,0],floor))
 out=posed.copy()
 out[ids]=q
 return out

def solve(meta,v,faces,ix,w,old):
 R,T=matrices(meta,ix,w,1.)
 posed=apply(R,v+old)+T
 fit=relax(meta,v,faces,posed)
 shift=np.linalg.solve(R,(fit-posed)[:,:,None])[:,:,0]
 main=old+shift
 R,T=matrices(meta,ix,w,.5)
 posed=apply(R,v+.5*main)+T
 mid=np.linalg.solve(R,(relax(meta,v,faces,posed,115)-posed)[:,:,None])[:,:,0]
 steps=[]
 for side in "LR":
  R,T=matrices(meta,ix,w,0.,side)
  posed=apply(R,v)+T
  fit=relax(meta,v,faces,posed,175)
  change=np.linalg.solve(R,(fit-posed)[:,:,None])[:,:,0]
  steps.append(change)
 return main,mid,*steps

def append(path):
 import io, json, struct
 raw=io.BytesIO(path.read_bytes())
 out=io.BytesIO()
 def read():return raw.read(struct.unpack('<I',raw.read(4))[0])
 def write(buf):
  out.write(struct.pack('<I',len(buf)));out.write(buf)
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
  assert 'HipMid' not in fields
  ids,offsets=fields['Squat']
  old=np.zeros_like(v)
  old[vec(ids,'<i')]=vector(offsets)*1000.
  def field(q,tolerance):
   ids=np.flatnonzero(np.linalg.norm(q,axis=1)>tolerance)
   return ids.astype('<i').tobytes(),q[ids].astype('<f').tobytes()
  def normals(p):
   a,b,c=faces.T
   n=np.cross(p[c]-p[a],p[b]-p[a])
   total=np.zeros_like(p)
   for i in (a,b,c):np.add.at(total,i,n)
   return total/np.maximum(1e-10,np.linalg.norm(total,axis=1)[:,None])
  main,mid,left,right=solve(meta,v,faces,ix,w,old)
  # Match the fully posed triangle normals. Computing normals on bind-space
  # offsets alone ignores the different rotations at adjacent vertices.
  bind_normals=vector(blocks[1])
  height=next(q[1]*1000 for name,parent,q in meta["bones"] if name=="ThighL")
  x,y,z=v.T
  mask=smooth(205.,147.,abs(y-height))*smooth(220.,164.,abs(x))
  def normal_offset(delta,bend,side=""):
   R,T=matrices(meta,ix,w,bend,side)
   world=apply(R,v+delta)+T
   desired=np.linalg.solve(R,normals(world)[:,:,None])[:,:,0]
   desired/=np.maximum(1.e-9,length(desired)[:,None])
   return (desired-bind_normals)*mask[:,None]
  end=normal_offset(main,1.)
  middle=normal_offset(mid+.5*main,.5)-.5*end
  for name,delta,n in [('Squat',main,end),('HipMid',mid,middle),('HipL',left,normal_offset(left,0.,'L')),('HipR',right,normal_offset(right,0.,'R'))]:
   assert np.isfinite(delta).all() and abs(delta).max()<120.
   fields[name]=field(delta*.001,1e-6)
   fields[name+'Normal']=field(n,1e-5)
  print(path.stem,lod,'hip shift mm',round(length(main-old).max(),3),'midpoint',round(length(mid).max(),3))
  write(json.dumps(list(fields)).encode())
  for ids,offsets in fields.values():
   write(ids);write(offsets)
 out.write(raw.read())
 path.write_bytes(out.getvalue())
if __name__=='__main__':
 import sys
 from pathlib import Path
 for tag in ['M','F','MX','FX']:append(Path(sys.argv[-1])/(tag+'.bin'))
