"""Two left elbow pose-space corrections in the bind frame. Godot xyz, metres."""
from pathlib import Path
import json,struct,io,sys
import numpy as np

# Local quaternions measured with elbow/angles.gd at approach and end of lift.
SAMPLES={
 'M': [((-.491,-.240,-.176,.819),(.202,-.472,.080,.854)),
       ((-.487,-.276,-.397,.727),(.219,-.511,.087,.827))],
 'F': [((-.434,-.211,-.124,.867),(.204,-.465,.078,.858)),
       ((-.487,-.269,-.333,.762),(.210,-.478,.080,.849))]}

def matrix(q):
 x,y,z,w=q/np.linalg.norm(q)
 m=np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
 return np.eye(3)+2*w*m+2*m@m

def unit_vec(v):return v/np.linalg.norm(v)

def solve(tag,meta,v,t,bones,weights,pose,trial=False):
 names=[b[0] for b in meta['bones']]
 origin=np.array(meta['bones'][names.index('ForeL')][2])
 fv=matrix(pose[0])
 rotations=np.repeat(np.eye(3)[None],len(names),axis=0)
 rotations[names.index('ForeL')]=fv
 rotations[names.index('RollL')]=fv@matrix(pose[1])
 # The local frame follows the humerus. Limit the solve to vertices
 # influenced solely by the two segments meeting at the elbow.
 group=np.isin(bones,[names.index(n) for n in ('ArmL','ForeL','RollL')])
 r=np.linalg.norm(v-origin,axis=1)
 allowed=((weights*group).sum(1)>.99999)&(r<.154)
 ids=np.flatnonzero(allowed)
 mapping=np.full(len(v),-1)
 mapping[ids]=np.arange(len(ids))
 faces=mapping[t]
 faces=faces[faces.min(1)>=0]
 a,b=np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]).T
 w=weights[ids]
 R=(rotations[bones[ids]]*w[:,:,None,None]).sum(1)
 base=v[ids]-origin
 start=(R@base[:,:,None])[:,:,0]
 u,_,vt=np.linalg.svd(R)
 directions=u@vt
 edges=base[b]-base[a]
 lengths=np.linalg.norm(edges,axis=1)
 goal=(.5*(directions[a]+directions[b])@edges[:,:,None])[:,:,0]
 strength=np.clip((.126-r[ids])/.052,0.,1.)
 strength=strength**2*(3-2*strength)
 count=np.maximum(1,np.bincount(a,minlength=len(ids)))[:,None]
 def mean(d):
  return np.column_stack([np.bincount(a,weights=y,minlength=len(ids)) for y in d.T])/count
 points=start.copy()
 relax,retain,length,align=.20,.019,.52,.15
 inflate,inside,outer,side=(.108,1.1,.28,.045) if tag=='M' else (.075,.64,.13,.01)
 if trial:relax,retain,length,align,inflate,side=.035,.008,.56,.085,0.,0.
 upper=unit_vec(origin-np.array(meta['bones'][names.index('ArmL')][2]))
 lower=unit_vec(fv@(np.array(meta['bones'][names.index('HandL')][2])-origin))
 axis=unit_vec(upper+lower)
 rest_normals=normals(v,t)[ids]
 average=np.einsum("nij,nj->ni",directions,rest_normals)
 for j in range(3):average=.55*average+.45*mean(average[b])
 average/=np.maximum(1.e-8,np.linalg.norm(average,axis=1))[:,None]
 # Compensate for curvature shrinkage in the smoothed bend.
 local_radius=.047 if tag=='M' else .034
 spacing=mean((lengths**2)[:,None])
 for j in range(3):spacing=.6*spacing+.4*mean(spacing[b])
 mid=np.exp(-((start@axis)/.082)**2)
 crease=unit_vec(lower-upper)
 direction=average@crease
 taper=1.-inside*np.clip(direction,0.,1.)-outer*np.clip(-direction,0.,1.)
 lift=average*spacing*(mid*inflate*taper/local_radius)[:,None]
 across=unit_vec(np.cross(upper,lower))
 lift+=across*(average@across*mid*side/local_radius)[:,None]*spacing
 for step in range(90):
  diff=points[b]-points[a]
  ratio=(1-lengths/np.maximum(1e-7,np.linalg.norm(diff,axis=1)))[:,None]
  # Project edge lengths and retain a small directional term to resist folds.
  correction=mean(length*ratio*diff+align*(diff-goal)+relax*diff)
  correction+=lift
  points+=strength[:,None]*correction-(retain+.17*(1.-strength[:,None]))*(points-start)
 delta=np.zeros_like(v)
 delta[ids]=np.linalg.solve(R,(points-start)[:,:,None])[:,:,0]
 assert np.isfinite(delta).all() and abs(delta).max()<.07

 return delta

def normals(v,t):
 a,b,c=t.T
 n=np.cross(v[c]-v[a],v[b]-v[a])
 accum=np.zeros_like(v)
 for col in t.T:np.add.at(accum,col,n)
 return accum/np.maximum(1.e-10,np.linalg.norm(accum,axis=1)[:,None])

ARM={
 'M':[(-.1794117,-.1009343,.218099,.9539689),(-.2468464,-.1371416,.282592,.9167338)],
 'F':[(-.2272291,-.1126713,.2787017,.9262815),(-.2815746,-.1406265,.3591563,.878605)]}

def inverse_edit(tag,idx,meta,bones,weights,edit):
 # Convert a posed, artist-authored adjustment into a pre-skinning delta.
 q,roll=SAMPLES[tag][idx]
 r=np.repeat(np.eye(3)[None],len(meta['bones']),axis=0)
 names=[b[0]for b in meta['bones']]
 r[names.index("ForeL")]=matrix(q)
 r[names.index("RollL")]=matrix(q)@matrix(roll)
 x=matrix(ARM[tag][idx])@(r[bones]*weights[:,:,None,None]).sum(1)
 amount=(1.22 if tag=='M' else 1.04) if not idx else (1.51 if tag=='M' else 1.41)
 return np.linalg.solve(x,edit[:,:,None])[:,:,0]*(amount/(2*np.arccos(q[-1])))

def append(path):
 f=io.BytesIO(path.read_bytes())
 out=io.BytesIO()
 def put(x):
  out.write(struct.pack('<I',len(x)))
  out.write(x)
 def get(copy=True):
  n=struct.unpack('<I',f.read(4))[0]
  x=f.read(n)
  if copy:put(x)
  return x
 def sparse(delta):
  idx=np.flatnonzero(np.linalg.norm(delta,axis=1)>1.e-6)
  put(idx.astype('<i').tobytes())
  put(delta[idx].astype('<f').tobytes())
 meta=json.loads(get())
 tag=path.stem[0]
 for lod in range(2):
  v=np.frombuffer(get(),'<f').reshape(-1,3).astype(float)
  get()
  bones=np.frombuffer(get(),'<i').reshape(-1,4)
  w=np.frombuffer(get(),'<f').reshape(-1,4)
  t=np.frombuffer(get(),'<i').reshape(-1,3)
  keys=json.loads(get(False))
  assert 'Squat' in keys and 'ElbowReach' not in keys
  sculpts=['SculptReach','SculptCarry']
  put(json.dumps([k for k in keys if k not in sculpts]+['ElbowReach','ElbowReachNormal','ElbowCarry','ElbowCarryNormal']).encode())
  edits={}
  for k in keys:
   if k in sculpts:
    edits[k]=(np.frombuffer(get(False),'<i'),np.frombuffer(get(False),'<f').reshape(-1,3))
   else:get();get()
  for idx,pose in enumerate(SAMPLES[tag]):
   delta=solve(tag,meta,v,t,bones,w,pose)
   if sculpts[idx] in edits:
    ids,d=edits[sculpts[idx]]
    if len(ids):delta[ids]+=inverse_edit(tag,idx,meta,bones[ids],w[ids],d)
   sparse(delta)
   sparse(normals(v+delta,t)-normals(v,t))
 out.write(f.read())
 path.write_bytes(out.getvalue())
if __name__=='__main__':
 for name in ['M','F','MX','FX']:append(Path(sys.argv[-1])/(name+'.bin'))
