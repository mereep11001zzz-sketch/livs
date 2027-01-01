"""Exact planar-triangle inverse, independent bisection and direct polygon clipping."""
from pathlib import Path
import numpy as np
src=(Path(__file__).resolve().parent.parent.parent/'parallel-r12/supply/geometry.py').read_text();exec(src[src.index('def tri('):src.index('controls=[]')])
s=(Path(__file__).resolve().parent.parent.parent/'parallel-r12/supply/analyze.py').read_text();exec(s[s.index('def vec_va('):s.index('# Stratified')])
def direct_inverse(V,p,A,guess=None):
 if np.any(V<0) or np.any(A<=0) or not np.all(np.isfinite(V)):raise ValueError("invalid volume/area")
 lo=p.min(axis=1);hi=p.max(axis=1);top,_=vec_va(hi,p,A)
 result=lo.copy();above=(V>0)&(V>=top)
 mean=(p[:,0]+.5*p[:,1:].sum(axis=1))/3
 result[above]=V[above]/A[above]+mean[above]
 interior=(V>0)&~above
 if not interior.any():return result
 ids=np.flatnonzero(interior);q=p[ids];a=A[ids];v=V[ids];l=lo[ids].copy();u=hi[ids].copy()
 h=(l+u)/2 if guess is None else np.clip(guess[ids],l,u)
 active=np.ones(len(h),bool)
 for _ in range(64):
  j=np.flatnonzero(active)
  if not len(j):break
  val,wet=vec_va(h[j],q[j],a[j]);res=val-v[j]
  done=abs(res)<=np.maximum(1,v[j])*2e-12
  active[j[done]]=False;j2=j[~done]
  if not len(j2):continue
  res=res[~done];der=wet[~done]
  l[j2]=np.where(res<0,h[j2],l[j2]);u[j2]=np.where(res>=0,h[j2],u[j2])
  trial=h[j2]-res/np.maximum(der,1e-30)
  h[j2]=np.where((trial>l[j2])&(trial<u[j2]),trial,(l[j2]+u[j2])/2)
 result[ids]=h
 return result
def bisection(V,p,A):
 l=p.min(axis=1);u=p.max(axis=1);top,_=vec_va(u,p,A);mean=(p[:,0]+.5*p[:,1:].sum(axis=1))/3
 u=np.where(V>top,V/A+mean+1,u)
 for _ in range(54):
  mid=l+(u-l)/2;q,_=vec_va(mid,p,A);l=np.where(q<V,mid,l);u=np.where(q<V,u,mid)
 return np.where(V==0,p.min(axis=1),l+(u-l)/2)
