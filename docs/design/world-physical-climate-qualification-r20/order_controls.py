"""Multiple incoming particle groups: same population, different insertion
orders, isolated from time integration. Compare exact raw moments before
streaming compression. This is an order sensitivity diagnostic."""
import json,numpy as np
from moving_column import add
from representative import moments
rng=np.random.default_rng(20270102)
rows=[]
for family in ('mixed','dry','same_mass','strong_correlation'):
 for case in range(10):
  size=24;s=1e-8;m=s*rng.uniform(.5,1,size);n=10**rng.uniform(-3,3,size)
  if family=='same_mass':m[:]=.75*s
  r=m*rng.uniform(0,1,size)
  if family=='dry':r[:]=0.
  if family=='strong_correlation':r=m*((m/s-.5)*1.8)
  den=rng.uniform(160,900,size);v=r/den
  A=np.column_stack((n,n*m,n*r,n*v));reference=moments(A)
  for order,i in [('ascending',np.argsort(m,kind='stable')),('descending',np.argsort(-m,kind='stable')),('random',rng.permutation(size))]:
   for mode in (0,1):
    X=np.zeros((2,4));ov=np.zeros(54 if mode else 8);discard=np.zeros(1);b=np.array([s*(1+1e-9)])
    for j in i:add(X,ov,n[j],m[j],r[j],v[j],b,discard)
    act=moments(X);e=np.abs(act-reference)/np.maximum(np.abs(reference),1e-300)
    rows.append(dict(family=family,case=case,order=order,representation=mode,error=e.tolist(),reference=reference.tolist(),state=X.tolist(),fallback=float(ov[24]) if mode else 0.,input=A.tolist(),permutation=i.tolist(),diagnostic=ov[8:42].tolist() if mode else []))
json.dump(rows,open('order-controls.json','w'),indent=1)
for family in ('mixed','dry','same_mass','strong_correlation'):
 for mode in (0,1):
  a=np.array([r['error'] for r in rows if r['family']==family and r['representation']==mode])
  print(family,mode,'M2 MR MV median',np.median(a[:,4:7],axis=0),'max',a[:,4:7].max(0),'R2 median',np.median(a[:,7]),flush=True)
print('DONE',len(rows))
