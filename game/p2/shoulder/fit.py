"""Estimate muscle motion from measured support and bone surfaces, in mm."""
from pathlib import Path
import numpy as np,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'arm'))
from inspect_mesh import index,mesh,parts
def poses(stage,src,tag):
 meta,l=parts(stage/(tag+'.bin'))
 info=index(meta,l)
 states={}
 with (src/(tag+'.pose')).open('rb') as f:
  for sex,lod,opts,state in map(json.loads,(src/'motion.jsonl').read_bytes().splitlines()):
   if sex!=tag:continue
   vs=[None]*5
   for i in [lod,2,3,4]:
    vs[i]=np.frombuffer(f.read(len(l[i][0])*12),'<f').reshape(-1,3).astype(float)*1000
   if lod:continue
   states[state,bool(opts)]=vs
 return meta,l,info,states
def inputs(meta,ly,info,vs):
 st=info[4][3]
 t=info[4][0];t=t[((t-st)%64<32).all(1)]
 return mesh(vs[2],info[2][0]),mesh(vs[4],t)

def fit_key(meta,l,info,states,frames,pose,tag,shift=1.35):
 # Build one rest-space displacement field from both test morphologies.
 ids=info[3][3]
 n=len(l[3][0])-ids
 side=np.zeros(n,dtype=bool)
 enabled=np.zeros(n,dtype=bool)
 for name,lr,kind,i,j in meta['arm_paths']['Muscle']:
  side[i-ids:j-ids]=lr=='L'
  if pose=='raise' and kind==1:continue
  if pose=='stride' and kind==1:continue
  if pose in ['reach','carry'] and lr!='L':continue
  if kind==0:enabled[i-ids:i-ids+16*12]=True
  else:enabled[i-ids:i-ids+16*11]=True
 key=np.zeros((n,3))
 cases=[]
 boneids,w=l[3][3:]
 for state in {'raise':['raise','half'],'stride':['stride'],'reach':['reach'],'carry':['carry','hold']}[pose]:
  matrices,x,y=frames[state]
  R=(matrices[boneids[ids:],:3,:]*w[ids:,:,None,None]).sum(1)
  coeff={'raise':1.,'half':.5,'stride':1.,'reach':x,'carry':y,'hold':y}[state]
  for opt in [False,True]:
   vs=states[(state,opt)]
   b,s=inputs(meta,l,info,vs)
   cases.append((vs[3][ids:],b,s,R,coeff))
 def smooth(d):
  x=d.reshape(-1,15,16,3)
  mid=(np.roll(x,-1,axis=2)+np.roll(x,1,axis=2))*.5
  z=(np.concatenate([x[:,:1],x[:,:-1]],axis=1)+np.concatenate([x[:,1:],x[:,-1:]],axis=1))*.5
  return (.62*x+.25*mid+.13*z).reshape(-1,3)
 hits=[]
 for points,b,s,R,k in cases:
  one=[]
  for tree,cap,goal in [(b,8.,1.75),(s,18.,shift)]:
   indices=[]
   for j in np.flatnonzero(enabled):
    co,no,tri,d=tree.find_nearest(points[j].tolist(),cap)
    if co is None:continue
    gap=(np.array(co)-points[j])@no
    if gap<goal+1.5:indices.append(j)
   one.append((tree,cap,goal,indices))
  hits.append(one)
 for _ in range(11):
  pressure=np.zeros_like(key)
  mag=np.zeros(n)
  for (points,b,s,R,k),tracks in zip(cases,hits):
   q=points+k*np.einsum('ni,nij->nj',key,R)
   for tree,cap,goal,indices in tracks:
    for j in indices:
     co,no,tri,d=tree.find_nearest(q[j].tolist(),cap)
     if co is None:continue
     no=np.asarray(no)
     gap=(np.asarray(co)-q[j])@no
     if gap>=goal:continue
     weight=1 if tree==b or d<5 else max(.0,1.-(d-5)/(cap-5))
     size=weight*(goal-gap)/k
     if size>mag[j]:
      mag[j]=size
      pressure[j]=-R[j]@no*size
  key=smooth(key+.65*pressure)
  key*=np.minimum(1.,12./np.maximum(1e-8,np.linalg.norm(key,axis=1)))[:,None]
  key[~enabled]=0.
 # Keep small attachment rings intact. Sliding them as a group prevents
 # the cap triangles from folding when their neighbours slide on the ball.
 for name,lr,kind,i,j in meta['arm_paths']['Muscle']:
  a=i-ids
  for start in (a,j-ids-16):
   ring=key[start:start+16]
   ring[:]=ring.mean(0)
  if name=='Deltoid' and tag=='M':
   sign=1. if lr=='L' else -1.
   if pose=='raise':
    key[a:a+16]=[sign*.45,2.35,0.]
    key[a+16:a+32]=[sign*3.8,2.1,0.]
    key[a+32:a+48]=[sign*1.6,1.0,0.]
   if pose=='carry' and lr=='L':
    key[a:a+16]=[.6,1.,0.]
    key[a+16:a+32]=[2.1,1.2,0.]
    key[a+32:a+48]=[1.25,.65,0.]
  if name=='TricepsLong' and tag=='M' and pose=='stride' and lr=='L':
   # Leave room for the inner boundary where a lean upper arm swings forward.
   for h,gain in [(2,.25),(3,1.),(4,.88),(5,.3)]:
    ring=key[a+16*h:a+16*(h+1)]
    taper=np.maximum(0.,np.sin(np.arange(16)*np.pi/8))[:,None]
    ring+=gain*taper*np.array([.58,.12,.51])
  if name=='TricepsLong' and tag=='F' and pose=='carry' and lr=='L':
   key[a+16:a+48]=[0.,0.,-3.]
 return key
def source(path,tag):
 return {state:(np.array(mat),x,y) for sex,lod,state,mat,x,y,p in map(json.loads,path.read_bytes().splitlines()) if sex==tag and not lod}
def evaluate(meta,l,info,data,frames,keys,tag):
 for (state,opt),vs in data.items():
  matrices,x,y=frames[state]
  i=info[3][3]
  d=keys['raise']*(1. if state in ['raise','both'] else .5 if state=='half' else 0.)+keys['stride']*float(state=='stride')+keys['reach']*x+keys['carry']*y
  if not d.any():continue
  boneids,w=l[3][3:]
  R=(matrices[boneids[i:],:3,:]*w[i:,:,None,None]).sum(1)
  v=vs[3].copy()
  v[i:]+=np.einsum('ni,nij->nj',d,R)
  t,names=info[3][:2]
  z=mesh(v,t)
  result=[]
  for j in [0,2,3,4]:
   pairs=z.overlap(z if j==3 else mesh(vs[j],l[j][1]if j==0 else info[j][0]))
   if j==3:pairs=[(a,b)for a,b in pairs if a<b and not set(t[a])&set(t[b])]
   if pairs:
    from collections import Counter
    detail=Counter((names[a],info[j][1][b] if j else 'skin')for a,b in pairs)
    result.append([j,len(pairs),detail.most_common(1)])
  if result and state!='both':print(tag,state,opt,result)
if __name__=='__main__':
 stage,src,posefile,dest=map(Path,sys.argv[-4:])
 for tag in 'MF':
  meta,l,info,data=poses(stage,src,tag)
  frames=source(posefile,tag)
  keys={k:fit_key(meta,l,info,data,frames,k,tag)for k in ['raise','stride','reach','carry']}
  for k,v in keys.items():print(tag,k,round(np.linalg.norm(v,axis=1).max(),2))
  np.savez(dest/(tag+'.npz'),**keys)
  evaluate(meta,l,info,data,frames,keys,tag)
