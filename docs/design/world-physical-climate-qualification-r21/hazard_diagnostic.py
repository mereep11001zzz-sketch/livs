"""Offline frozen-state stiffness of the R20/R21 collision kernel.
This is not a time history. Use exact saved final states, no fitting."""
import numpy as np,json,pathlib
from moving_column import fixture,geometry,table,TR
from numba import njit
@njit
def hazard(X,D,V,T,dz,h):
 out=np.zeros(X.shape[:3]);N=X[:,:,:,0]
 for k in range(X.shape[1]):
  for q in range(2):
   for r in range(q,2):
    if q!=r and T[k]>=TR:continue
    for i in range(X.shape[2]):
     if N[q,k,i]<=0:continue
     for j in range(i if q==r else 0,X.shape[2]):
      if N[r,k,j]<=0:continue
      vi=V[q,k,i];vj=V[r,k,j];spread=.2*max(vi,vj) if q==r else 0.
      K=np.pi/4*(D[q,k,i]+D[r,k,j])**2*np.sqrt((vi-vj)**2+spread**2)*(.3 if q==r==1 else .5)*h/dz
      if q==r and i==j:out[q,k,i]+=K*N[q,k,i]
      else:
       out[q,k,i]+=K*N[r,k,j];out[r,k,j]+=K*N[q,k,i]
 return out
def read(path,prefix,key):
 z=np.load(path);return z[prefix+key]
def diag(path,prefix,name,case):
 X=read(path,prefix,'state');T=read(path,prefix,'profile')[-1,0];n=X.shape[1];f=fixture(n,case);tm,td,ta=table('column_8elements');D,V,A,*_=geometry(X,T,f['p'],f['rho'],1,tm,td,ta)
 rows=[]
 for h in [2.5,1.25,.625,.3125]:
  H=hazard(X,D,V,T,f['dz'],h)
  for q in range(2):
   weights=X[q,:,:,0];mass=X[q,:,:,1];active=weights>0
   rr=dict(snapshot=name,phase=q,h=h,active=int(active.sum()),max=float(H[q][active].max()) if active.any() else 0.)
   for lim in [.2,1.,10.,100.]:
    mask=active&(H[q]>lim)
    rr[str(lim)]=dict(nodes=int(mask.sum()),num_fraction=float(weights[mask].sum()/max(weights.sum(),1e-300)),mass_fraction=float(mass[mask].sum()/max(mass.sum(),1e-300)))
   rows.append(rr)
 return rows
if __name__=='__main__':
 rows=[];root=pathlib.Path('../../r20/work/readback/restored/batch/parts')
 for k in ['batch-001','batch-002']:rows+=diag(root/(k+'.npz'),k+'-',k,'mixed_seeded')
 for p in sorted(pathlib.Path('parts').glob('short-*.npz')):rows+=diag(p,'',p.stem,'mixed_seeded')
 json.dump(rows,open('hazard-results.json','w'),indent=2)
 for r in rows:
  if r['h']==.625 and r['phase']==1:print(r['snapshot'],r['max'],r['0.2'],r['1.0'])
