"""Signed swept skin volume (mL) as a cubic of one regional shape coefficient.
Before bone motion each vertex is affine in the long term shape controls. The
linear term in a depot coefficient is quadratic in the other shape keys, the
second term is affine, the third is constant. No framewise surface integration.
"""
import numpy as np
NAMES=('DepotBelly','DepotArm','DepotThigh')

def polynomial(v,t,deltas):
 if NAMES[0] not in deltas:return {}
 edges=np.vstack([t[:,[i,(i+1)%3]] for i in range(3)])
 e,n=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
 boundary=np.unique(e[n!=2])
 seen=np.zeros(len(t),bool)
 data={}
 for name in NAMES:
  j,delta=deltas[name]
  assert not np.intersect1d(j,boundary).size
  use=np.any(np.isin(t,j),axis=1)
  assert not (use&seen).any(),name
  seen|=use
  faces=t[use].T
  def sparse(key):
   d=np.zeros_like(v)
   ids,vec=deltas[key]
   d[ids]=vec
   return d[faces]
  q=sparse(name)
  a=v[faces]
  terms={'':a}
  for k in deltas:
   if k in NAMES or k in ('Blink','HalfBlink','Points','Pigment'):continue
   x=sparse(k)
   if x.any():terms[k]=x
  # Godot clockwise winding. Polarize the signed volume for three displacement fields.
  def det(x,y,z):
   return float((np.cross(y[1],x[0])*z[2]).sum()*(1e6/6))
  def linear(x,y):return det(q,x,y)+det(x,q,y)+det(x,y,q)
  one=[]
  two=[]
  for i,(key,x) in enumerate(terms.items()):
   for j,(key2,y) in enumerate(terms.items()):
    if j<i:continue
    c=linear(x,y)+(linear(y,x) if j>i else 0)
    if abs(c)>1e-8:one.append([key,key2,c])
   c=det(q,q,x)+det(q,x,q)+det(x,q,q)
   if abs(c)>1e-8:two.append([key,c])
  data[name]=[one,two,det(q,q,q)]
 return data
