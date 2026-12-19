"""Localized pose corrections around the axilla. Godot XYZ in metres."""
import numpy as np
def fit_axilla(rest,tri,posed,R,pivot):
 # Permit small stretches. Above the threshold distribute strain to both one-rings.
 e=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
 radius=np.linalg.norm(rest-pivot+[0,.075,0],axis=1)
 region=radius<.134
 e=e[region[e].any(axis=1)]
 used,local=np.unique(e,return_inverse=True)
 a,b=local.reshape(-1,2).T
 original=posed[used]
 actual=original.copy()
 length=np.maximum(.00001,np.linalg.norm(rest[used[a]]-rest[used[b]],axis=1))
 fade=np.clip((.134-radius[used])/.056,0.,1.)**1.25
 count=np.maximum(1,np.bincount(a,minlength=len(used)))
 for _ in range(100):
  d=actual[b]-actual[a]
  ratio=np.linalg.norm(d,axis=1)/length
  error=1.-np.clip(ratio,.83,1.16)/np.maximum(ratio,.001)
  force=(d*error[:,None]+.15*(d-original[b]+original[a]))
  mean=np.stack([np.bincount(a,weights=f,minlength=len(used)) for f in force.T],axis=1)/count[:,None]
  actual+=mean*fade[:,None]*.87-(actual-original)*.002
 out=np.zeros_like(rest)
 out[used]=np.linalg.solve(R[used],(actual-original)[:,:,None])[:,:,0]
 return out

def solve(metadata,tag,rest,faces,bones,w,key,delta):
 import json
 from pathlib import Path
 data=json.loads(Path(__file__).with_name('shoulder.json').read_bytes())[tag]
 sample={'Raise':'raise','ElbowReach':'reach','ElbowCarry':'carry','WalkLeft':'stride','WalkRight':'reverse'}[key]
 names=[n for n,p,v in metadata['bones']]
 frames=np.array([data[sample].get(n,np.eye(4,3)) for n in names])
 t=np.sum(frames[bones]*w[:,:,None,None],axis=1)
 R=t[:,:3,:].transpose(0,2,1)
 v=np.einsum('nij,nj->ni',R,rest+delta)+t[:,3,:]
 for side in ('LR' if sample in ['raise','stride','reverse'] else 'L'):
  pivot=np.array(metadata['bones'][names.index('Arm'+side)][2])
  delta+=fit_axilla(rest,faces,v,R,pivot)
 return delta

def append(path):
 import io,struct,json
 from elbow import normals
 source=io.BytesIO(path.read_bytes())
 dest=io.BytesIO()
 def get():
  return source.read(struct.unpack('<I',source.read(4))[0])
 def put(buf):
  dest.write(struct.pack('<I',len(buf)))
  dest.write(buf)
  return buf
 def array(buf):return np.frombuffer(buf,'<f').reshape(-1,3).astype(float)
 meta=json.loads(put(get()))
 for lod in (0,1):
  v=array(put(get()))
  put(get())
  bones=np.frombuffer(put(get()),'<i').reshape(-1,4)
  w=np.frombuffer(put(get()),'<f').reshape(-1,4)
  t=np.frombuffer(put(get()),'<i').reshape(-1,3)
  fields=json.loads(get())
  extra=['WalkLeft','WalkLeftNormal','WalkRight','WalkRightNormal']
  put(json.dumps(fields+extra).encode())
  updates={}
  for field in fields:
   ib,db=get(),get()
   if field in ('ElbowReach','ElbowCarry','Raise'):
    change=np.zeros_like(v)
    change[np.frombuffer(ib,'<i')]=array(db)
    updates[field]=solve(meta,path.stem[0],v,t,bones,w,field,change)
    if field+'Normal' in fields:updates[field+'Normal']=normals(v+updates[field],t)-normals(v,t)
   if field in updates:
    d=updates[field]
    ids=np.flatnonzero(np.linalg.norm(d,axis=1)>1e-6)
    ib=ids.astype('<i').tobytes()
    db=d[ids].astype('<f').tobytes()
   put(ib);put(db)
  for key in extra[::2]:
   correction=solve(meta,path.stem[0],v,t,bones,w,key,np.zeros_like(v))
   for d in (correction,normals(v+correction,t)-normals(v,t)):
    ids=np.flatnonzero(np.linalg.norm(d,axis=1)>1e-6)
    put(ids.astype('<i').tobytes())
    put(d[ids].astype('<f').tobytes())
 dest.write(source.read())
 path.write_bytes(dest.getvalue())


def adjust_transition(path):
 """Fit the high-arm, near-straight and deeply bent stages of grasp separately."""
 import io,struct,json
 from pathlib import Path
 from elbow import normals
 source=io.BytesIO(path.read_bytes())
 dest=io.BytesIO()
 def get():return source.read(struct.unpack('<I',source.read(4))[0])
 def put(b):
  dest.write(struct.pack('<I',len(b)))
  dest.write(b)
  return b
 meta=json.loads(put(get()))
 data=json.loads(Path(__file__).with_name('transition.json').read_bytes())[path.stem[0]]
 names=[n for n,p,v in meta['bones']]
 frames=np.array([data['transforms'].get(n,np.eye(4,3)) for n in names])
 pivot=np.array(meta['bones'][names.index('ArmL')][2])
 for lod in (0,1):
  v=np.frombuffer(put(get()),'<f').reshape(-1,3).astype(float)
  put(get())
  bones=np.frombuffer(put(get()),'<i').reshape(-1,4)
  w=np.frombuffer(put(get()),'<f').reshape(-1,4)
  t=np.frombuffer(put(get()),'<i').reshape(-1,3)
  fields=json.loads(get())
  put(json.dumps(fields+['Advance','AdvanceNormal']).encode())
  q=v.copy()
  for k in fields:
   ib,db=put(get()),put(get())
   if k in ('ElbowReach','ElbowCarry'):
    q[np.frombuffer(ib,'<i')]+=data[k]*np.frombuffer(db,'<f').reshape(-1,3)
  transforms=(frames[bones]*w[:,:,None,None]).sum(1)
  r=transforms[:,:3,:].transpose(0,2,1)
  posed=np.einsum('nij,nj->ni',r,q)+transforms[:,3,:]
  shift=fit_axilla(v,t,posed,r,pivot)
  for d in (shift,normals(q+shift,t)-normals(q,t)):
   indices=np.flatnonzero(np.linalg.norm(d,axis=1)>1.e-6)
   put(indices.astype('<i').tobytes())
   put(d[indices].astype('<f').tobytes())
 dest.write(source.read())
 path.write_bytes(dest.getvalue())
