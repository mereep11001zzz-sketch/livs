"""Analyze local skin patch boundary loops after exact rectangle clipping of fixed O."""
import numpy as np,pathlib,json
P=pathlib.Path(__file__).resolve().parent
d=np.load(P.parent/'w138-body/candidate-O.npz');v=d['exterior_v'];f=d['exterior_f']
def clip_polygon(poly,axis,val,keepge):
 # exact split using threshold; return inside,outside as coordinate arrays
 inside=[];outside=[]
 for a,b in zip(poly,np.roll(poly,-1,axis=0)):
  sa=(a[axis]-val)*(1 if keepge else -1);sb=(b[axis]-val)*(1 if keepge else -1)
  if sa>=-1e-12:inside.append(a)
  if sa<=1e-12:outside.append(a)
  if (sa>1e-12 and sb<-1e-12) or (sa<-1e-12 and sb>1e-12):
   t=(val-a[axis])/(b[axis]-a[axis]);p=a+t*(b-a);p[axis]=val;inside.append(p);outside.append(p)
 def clean(l):
  q=[]
  for p in l:
   if not q or np.linalg.norm(p-q[-1])>1e-12:q.append(p)
  if len(q)>1 and np.linalg.norm(q[0]-q[-1])<1e-12:q.pop()
  return np.array(q)
 return clean(inside),clean(outside)
def split_region(v,f,box,remove=True):
 # only faces with bbox overlaps all constraints; preserve untouched f exactly
 vertices=v.tolist();mp={tuple(np.round(p,11)):i for i,p in enumerate(v)};out=[];removed=[];removed_src=[]
 def add(p):
  k=tuple(np.round(p,11))
  if k not in mp:mp[k]=len(vertices);vertices.append(p.tolist())
  return mp[k]
 def fan(poly,which):
  if len(poly)<3:return
  ids=[add(p) for p in poly]
  for j in range(1,len(ids)-1):
   if len({ids[0],ids[j],ids[j+1]})==3:which.append([ids[0],ids[j],ids[j+1]])
 t=v[f];candidate=np.ones(len(f),bool)
 for axis,val,ge in box:
  candidate&=(t[:,:,axis].max(1)>=val-1e-12) if ge else (t[:,:,axis].min(1)<=val+1e-12)
 for i in range(len(f)):
  if not candidate[i]:out.append(f[i]);continue
  poly=t[i];parts=[]
  for axis,val,ge in box:
   if len(poly)<3:break
   poly,outer=clip_polygon(poly,axis,val,ge)
   if len(outer)>=3:parts.append(outer)
  if len(poly)<3:
   out.append(f[i]);continue
  # actual overlap: preserve fragments and gather removed region
  for p in parts:fan(p,out)
  fan(poly,removed);removed_src.append(i)
 return np.array(vertices),np.asarray(out,np.int32),np.asarray(removed,np.int32),np.array(removed_src)
def loops(f):
 e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);es,n=np.unique(e,axis=0,return_counts=True);b=es[n==1];adj={}
 for a,c in b:adj.setdefault(a,[]).append(c);adj.setdefault(c,[]).append(a)
 bad={int(k):len(x) for k,x in adj.items() if len(x)!=2};ret=[];seen=set()
 if bad:return ret,bad
 for a in adj:
  if a in seen:continue
  seq=[a];last=-1;cur=a
  while True:
   c=next(x for x in adj[cur] if x!=last)
   if c==a:break
   if c in seen or c in seq:raise ValueError('loop')
   seq.append(c);last,cur=cur,c
  seen.update(seq);ret.append(np.array(seq))
 return ret,bad
def crossing(poly):
 a=poly;b=np.roll(poly,-1,axis=0);n=len(a);p=a[:,None,:];q=a[None,:,:];r=(b-a)[:,None,:];s=(b-a)[None,:,:]
 def cross(a,b):return a[...,0]*b[...,1]-a[...,1]*b[...,0]
 den=cross(r,s);u=cross(q-p,r)/np.where(den==0,np.nan,den);t=cross(q-p,s)/np.where(den==0,np.nan,den)
 return int(((t>1e-8)&(t<1-1e-8)&(u>1e-8)&(u<1-1e-8)).sum()/2)
if __name__=='__main__':
 for side in [-1,1]:
  for x in [.035,.05,.065]:
   for bottom in [.81,.817,.823]:
    box=[(0,-x,True),(0,x,False),(2,bottom,True),(2,.905,False),(1,0,side>0)]
    vv,ff,rr,ii=split_region(v,f,box);ll,bad=loops(rr)
    print(side,x,bottom,len(rr),[len(l) for l in ll],len(bad),[crossing(vv[l][:,[0,2]]) for l in ll])
