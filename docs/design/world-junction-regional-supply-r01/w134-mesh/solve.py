"""Local angularly varying seam interpolation. No production. Original source retained."""
import hashlib,json,pathlib,numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, vstack, eye
from scipy.sparse.linalg import lsqr
from scipy.optimize import brentq
P=pathlib.Path(__file__).resolve().parent
S=P.parent/'w132-body/parallel/field-local.npz'
s=np.load(S); ev=s['exterior_v'];ef=s['exterior_f'];v=s['pelvis_3_v'];pf=s['pelvis_3_f'];f=np.vstack([pf,s['pelvis_3_cap']])
assert hashlib.sha256(S.read_bytes()).hexdigest()=='0661743c7d1fa4a5ab3cbed2a175ec2b7784ebd72f77ede02ba50f8edf7404e0'
dist,iv=cKDTree(v).query(ev)
fix=np.any(np.isclose(ev[:,2,None],[.95,1.015,1.08],atol=1e-9,rtol=0),axis=1)
ix=np.where((dist<1e-10)&(ev[:,2]>.950000001)&(ev[:,2]<1.079999999)&~fix)[0]
assert len(ix)==8831
lookup={int(x):i for i,x in enumerate(ix)}
edges=np.unique(np.sort(np.vstack([ef[:,[0,1]],ef[:,[1,2]],ef[:,[2,0]]]),axis=1),axis=0)
adj={}
for a,b in edges:
 adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
rows=[];cols=[];vals=[];rhs=[];weights=[]
def add(nodes,coefs,weight):
 j=len(rhs); fixed=np.zeros(2)
 for n,c in zip(nodes,coefs):
  if n in lookup:rows.append(j);cols.append(lookup[n]);vals.append(c*weight)
  else:fixed+=c*ev[n,:2]
 rhs.append(-fixed*weight)
# divided difference between incoming/outgoing z edges; same-z neighbor averaging weakly controls circumferential ripples
for i in list(ix)+list(np.where(fix&(dist<1e-10))[0]):
 z=ev[i,2]; neighbours=np.array(adj.get(i,[]),int)
 if not len(neighbours):continue
 lo=neighbours[ev[neighbours,2]<z-1e-8];hi=neighbours[ev[neighbours,2]>z+1e-8]
 if len(lo) and len(hi):
  dl=z-ev[lo,2].mean();dh=ev[hi,2].mean()-z
  # physical normalized curvature; smooth slope at the ring; compensate nonuniform heights
  a=dh/(dl+dh); b=dl/(dl+dh)
  add([i,*lo,*hi],[1,*([-a/len(lo)]*len(lo)),*([-b/len(hi)]*len(hi))], (20 if fix[i] else 1)*.002/(min(dl,dh)))
 # within-ring Laplacian target old curvature, not smoothing around ring by blanket shrink
 same=neighbours[np.abs(ev[neighbours,2]-z)<1e-8]
 if len(same) and i in lookup:
  nodes=[i,*same];coeff=[1,*([-1/len(same)]*len(same))]
  target=sum(c*ev[n,:2] for n,c in zip(nodes,coeff))
  add(nodes,coeff,.15);rhs[-1]+=.15*target
# closeness to old: retain local identity against unconstrained flattening
for i in ix:
 add([i],[1],.03);rhs[-1]+=.03*ev[i,:2]
A=coo_matrix((vals,(rows,cols)),shape=(len(rhs),len(ix))).tocsr();rhs=np.array(rhs)
sol=np.column_stack([lsqr(A,rhs[:,j],atol=1e-10,btol=1e-10,iter_lim=1500)[0] for j in range(2)])
mod=v.copy();mod[iv[ix],:2]=sol
# allow only intended matched vertices
assert len(set(iv[ix]))==len(ix)
def vol(v):
 t=v[f];return abs(np.einsum('ni,ni->n',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)
old=vol(v)
z=v[:,2];t=np.where(z<1.015,(z-.95)/.065,(z-1.015)/.065);bubble=np.clip(16*t*t*(1-t)**2,0,1);bubble[(z<=.950000001)|(z>=1.079999999)|(abs(z-1.015)<1e-9)]=0
# volume correction uses positive, ring-preserving smooth bubble; only recorded moved vertices.
sel=np.zeros(len(v),bool);sel[iv[ix]]=True;bubble[~sel]=0
def comp(q,c):
 a=q.copy();a[:,:2]*=(1+c*bubble[:,None]);return a
# E uses ring polygon area of matched triangles via unique circumferential edges, supplied geometry z unchanged.
def section_area(q,h):
 tri=q[pf];zz=tri[:,:,2];active=(zz.min(1)<h)&(zz.max(1)>h);tri=tri[active];zz=zz[active]
 n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);ep=np.zeros((len(tri),2,2));cnt=np.zeros(len(tri),int)
 for a,b in [(0,1),(1,2),(2,0)]:
  ids=np.where((zz[:,a]<h)!=(zz[:,b]<h))[0];t=(h-zz[ids,a])/(zz[ids,b]-zz[ids,a]);ep[ids,cnt[ids]]=tri[ids,a,:2]+t[:,None]*(tri[ids,b,:2]-tri[ids,a,:2]);cnt[ids]+=1
 assert (cnt==2).all()
 a,b=ep[:,0],ep[:,1];flip=((b-a)*np.column_stack([-n[:,1],n[:,0]])).sum(1)<0;c=a[:,0]*b[:,1]-a[:,1]*b[:,0]
 return abs(np.where(flip,-c,c).sum()/2)
# D: unconstrained interpolation then integral correction; E: per-level approximate old area constraint, retain volume.
zlevels=np.unique(np.round(z,10));ratio=[]
for h in zlevels:
 if h in [.95,1.015,1.08]:ratio.append(1);continue
 # use adjacent sample just above ring; geometry same topology
 h2=h+1e-7
 ratio.append(np.sqrt(section_area(v,h2)/section_area(mod,h2)))
rr=np.interp(z,zlevels,ratio);rr[~sel]=1
E=mod.copy();E[:,:2]*=rr[:,None]
result={}
for tag,q in [('D',mod),('E',E)]:
 c=brentq(lambda c:vol(comp(q,c))-old,-.5,.5,xtol=1e-14);q=comp(q,c)
 out=ev.copy();out[ix]=q[iv[ix]]
 np.savez_compressed(P/f'candidate-{tag}.npz',pelvis_3_v=q,exterior_changed_indices=ix,exterior_changed_v=out[ix],source_blob='b7f83d963cb90ff61ca138aeb1dbe87e2099552d')
 result[tag]={'volume_correction':c,'volume_difference_ml':(vol(q)-old)*1e6,'max_displacement_mm':float(np.max(np.linalg.norm(q-v,axis=1))*1000),'anchor_equal':bool(np.array_equal(q[~sel],v[~sel]))}
(P/'optimization.json').write_text(json.dumps(result,indent=2))
print(result)
