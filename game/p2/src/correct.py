"""Fit a pose corrective per cage and LOD to reduce axillary stretching.
Jacobi edge projections at full abduction, converted back through LBS.
Offsets are baked into the game data, leaving the authored neutral mesh intact.
"""
import sys, json, struct, io
from pathlib import Path
import numpy as np
def untangle(v,tri):
 from mathutils.bvhtree import BVHTree
 pts=v.copy()
 faces=tri.tolist()
 neighbors=[set() for _ in range(len(pts))]
 for a,b,c in faces:
  neighbors[a].update((b,c));neighbors[b].update((a,c));neighbors[c].update((a,b))
 for k in range(40):
  bvh=BVHTree.FromPolygons(pts.tolist(),faces,all_triangles=True)
  bad=[(i,j) for i,j in bvh.overlap(bvh) if i<j and not set(faces[i]).intersection(faces[j])]
  if k==0:start=len(bad)
  if not bad:break
  active=set(n for pair in bad for face in pair for n in faces[face])
  ring=set(n for i in active for n in neighbors[i])-active
  updated=pts.copy()
  for j in active|ring:
   delta=pts[list(neighbors[j])].mean(0)-pts[j]
   updated[j]+=delta*(.52 if j in active else .17)
  pts=updated
 print('nonadjacent pairs',start,len(bad),'peak local change',round(np.linalg.norm(v-pts,axis=1).max(),6))
 return pts
def rotation(a):
 x,y=np.cos(a),np.sin(a)
 return np.array([[x,-y,0],[y,x,0],[0,0,1]])
def compute(meta,rest,bone,w,faces,bend=False):
 bones=meta['bones'];mapping={n:i for i,(n,p,q) in enumerate(bones)}
 r=np.zeros((len(bones),3,3));t=np.zeros((len(bones),3))
 sel=np.zeros(len(rest),bool)
 for i,(n,p,q) in enumerate(bones):
  alpha=0
  if n[:-1]=='Arm':alpha=.95
  if n[:-1]=='Clavicle':alpha=.19
  if n[-1:]=='R':alpha=-alpha
  if bend:alpha={"Thigh":-.78,"Shin":1.48,"Wrap":.74,"Patella":.9768,"Foot":-.70}.get(n[:-1],.27 if n=="Spine" else 0.)
  rot_i=rotation(alpha)
  if bend:rot_i=rot_i[np.ix_([2,0,1],[2,0,1])]
  if p:
   j=mapping[p];r[i]=r[j]@rot_i
   t[i]=t[j]+(r[j]-r[i])@q
  else:r[i]=np.eye(3)
  if n[:-1] in (('Thigh','Shin') if bend else ('Arm',)):sel|=np.linalg.norm(rest-q,axis=1)<(.19 if bend else .206)
 R=np.sum(r[bone]*w[:,:,None,None],axis=1)
 T=np.sum(t[bone]*w[:,:,None],axis=1)
 posed=(R@rest[:,:,None])[:,:,0]+T
 edges=np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]])
 edges=edges[sel[edges].any(axis=1)]
 a,b=edges.T
 length=np.linalg.norm(rest[a]-rest[b],axis=1)
 q=posed.copy()
 left,_,right=np.linalg.svd(R)
 rot=left@right
 goal=(.5*(rot[a]+rot[b])@(rest[a]-rest[b])[:,:,None])[:,:,0]
 weights=sel.astype(float)
 w_a=weights[a];w_b=weights[b]
 ratio=w_a/np.maximum(.01,w_a+w_b)
 counts=np.maximum(np.bincount(a,minlength=len(q)),1)
 def norms():return np.linalg.norm(q[a]-q[b],axis=1)
 def describe():return np.round(np.quantile(norms()/np.maximum(length,1.e-7),[.05,.95,.99]),3)
 before=describe()
 for i in range(275):
  delta=q[a]-q[b]
  diff=(length/np.maximum(norms(),1.e-8)-1)*ratio
  for axis in range(3):
   q[:,axis]+=1.12*np.bincount(a,weights=diff*delta[:,axis]+.19*(goal[:,axis]-delta[:,axis])*ratio,minlength=len(q))/counts
  q+=.00085*(posed-q)
 q[sel]=untangle(q,faces)[sel]
 correction=np.linalg.solve(R,(q-posed)[:,:,None])[:,:,0]
 if bend and 'knee' in meta:
  from knee_form import sleeve,smooth
  pivot=np.array(bones[mapping['ShinL']][2])
  local=(rest-pivot)*1000
  coverage,_=sleeve(local)
  correction*=1.-coverage[:,None]
  y,z=local.T[1:]
  correction[:,2]+=.006*smooth(-105,-46,y)*smooth(52,8,y)*smooth(-2,25,z)
  # Constrain the second projection to the protected volume instead of
  # collapsing the extensor path to minimize edge strain.
  start=posed+(R@correction[:,:,None])[:,:,0]
  q=start.copy()
  free=smooth(148,88,abs(y))
  limit=.0038*free*(1.-.5*smooth(4,25,z))
  for it in range(48):
   delta=q[a]-q[b]
   diff=(length/np.maximum(norms(),1.e-8)-1)*ratio
   for axis in range(3):
    q[:,axis]+=1.25*np.bincount(a,weights=diff*delta[:,axis],minlength=len(q))/counts
   gap=q-start
   q=start+gap*np.minimum(.985,limit/np.maximum(np.linalg.norm(gap,axis=1),1.e-10))[:,None]
  correction+=np.linalg.solve(R,(q-start)[:,:,None])[:,:,0]
 assert np.isfinite(correction).all() and abs(correction).max()<.15
 print('edge ratios 05 95 99',before,describe(),'peak offset',round(np.linalg.norm(correction,axis=1).max(),4))
 return correction
sys.path.insert(0,str(Path(__file__).parent))
from volume_coeff import polynomial
def fix(path):
 src=io.BytesIO(path.read_bytes());out=io.BytesIO()
 def fetch(copy=True):
  n=struct.unpack('<I',src.read(4))[0];b=src.read(n)
  if copy:send(b)
  return b
 def send(b):
  out.write(struct.pack('<I',len(b)));out.write(b)
 meta=json.loads(fetch(False))
 meta["depots"]=[]
 for lod in range(2):
  pos=np.frombuffer(fetch(False),'<f').reshape(-1,3).astype(float)
  normal=fetch(False)
  bone=np.frombuffer(fetch(False),'<i').reshape(-1,4)
  w=np.frombuffer(fetch(False),'<f').reshape(-1,4)
  faces=np.frombuffer(fetch(False),'<i').reshape(-1,3)
  old=pos;pos=untangle(pos,faces)
  send(pos.astype('<f').tobytes())
  nn=np.frombuffer(normal,'<f').reshape(-1,3).copy()
  changed=np.linalg.norm(old-pos,axis=1)>1.e-6
  raw=np.zeros_like(pos)
  a,b,c=faces.T
  normals=np.cross(pos[c]-pos[a],pos[b]-pos[a])
  for ix in [a,b,c]:np.add.at(raw,ix,normals)
  nn[changed]=(raw/np.maximum(1.e-10,np.linalg.norm(raw,axis=1)[:,None]))[changed]
  send(nn.tobytes());send(bone.tobytes());send(w.tobytes());send(faces.tobytes())
  keys=json.loads(fetch(False))
  assert 'Raise' not in keys
  names=['Blink','HalfBlink','Chest','ChestWidth','ChestSet','ChestHeight','ChestProfile','Pectoral','Abdominal','Waist','RibWidth','RibDepth','DepotArm','DepotBelly','DepotThigh','Biceps','Quadriceps']
  names+=[k for k in ('BellyGrip','Triceps','Flexors','Extensors','Hand','PalmDepth','Digits','FingerPad','Thenar','FootWidth','Instep','Toes','ToePad','Heel','HeelSeat') if k in keys]
  send(json.dumps(keys+[k+'Normal' for k in names]+['Raise','Squat']).encode())
  normals={}
  deltas={}
  foot={}
  if 'HeelSeat' in keys:
   from extremities import foot_fields
   axis=next(np.array(p)*1000 for n,parent,p in meta["bones"] if n=="FootL")
   def sample(v):return foot_fields(v*1000,path.stem[0],axis[1],axis[0])
   initial=sample(old)
   for key,q in sample(pos).items():foot[key]=(q-initial[key])*.001
  for k in keys:
   ii=np.frombuffer(fetch(False),'<i')
   offsets=np.frombuffer(fetch(False),'<f').reshape(-1,3)
   if k in foot:
    # Correct the smooth field on the final untangled surface. Authored
    # edits beyond that field are retained, including on the reduced LOD.
    q=foot[k]
    q[ii]+=offsets
    ii=np.flatnonzero(np.linalg.norm(q,axis=1)>1.e-6)
    offsets=q[ii].astype('<f')
   send(ii.astype('<i').tobytes());send(offsets.tobytes())
   deltas[k]=(ii,offsets)
   if k not in names:continue
   shaped=pos.copy();shaped[ii]+=offsets
   def vertex_normals(x):
    a,b,c=faces.T
    n=np.cross(x[c]-x[a],x[b]-x[a])
    sums=np.zeros_like(x)
    for j in [a,b,c]:np.add.at(sums,j,n)
    return sums/np.maximum(1.e-10,np.linalg.norm(sums,axis=1)[:,None])
   normals[k]=vertex_normals(shaped)-vertex_normals(pos)
  meta["depots"].append(polynomial(pos,faces,deltas))
  for k in names:
   mask=np.where(np.linalg.norm(normals[k],axis=1)>1e-6)[0]
   send(mask.astype('<i').tobytes());send(normals[k][mask].astype('<f').tobytes())
  for bend in [False,True]:
   result=compute(meta,pos,bone,w,faces,bend)
   idx=np.flatnonzero(np.linalg.norm(result,axis=1)>1.e-6)
   send(idx.astype('<i').tobytes());send(result[idx].astype('<f').tobytes())
 out.write(src.read())
 header=json.dumps(meta,separators=(',',':')).encode()
 path.write_bytes(struct.pack('<I',len(header))+header+out.getvalue())
if __name__=='__main__':
 from elbow import append
 from shoulder import append as shoulder,adjust_transition
 for name in ['M','F','MX','FX']:
  print(name)
  path=Path(sys.argv[-1])/(name+'.bin')
  fix(path)
  append(path)
  shoulder(path)
  adjust_transition(path)
  from flexion import append as knee_fields
  knee_fields(path)
  from hip_form import append as hip_fields
  hip_fields(path)
