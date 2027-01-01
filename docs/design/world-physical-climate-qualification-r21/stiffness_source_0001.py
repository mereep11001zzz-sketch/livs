"""Split a saved state's frozen hazard by same/mixed pair, and how much
of mixed collector depletion is small droplets. Diagnostic, not solver."""
import pathlib,numpy as np,json
from moving_column import fixture,geometry,table,TR
from numba import njit
@njit
def channels(X,D,V,T,dz,h):
 out=np.zeros((*X.shape[:3],3));N=X[:,:,:,0];M=X[:,:,:,1]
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
      kind=0 if q==r else 1
      if q!=r and (M[q,k,i]/N[q,k,i])<=.0001*(M[r,k,j]/N[r,k,j]):kind=2
      if q==r and i==j:out[q,k,i,kind]+=K*N[q,k,i]
      else:
       out[q,k,i,kind]+=K*N[r,k,j];out[r,k,j,kind]+=K*N[q,k,i]
 return out
def one(p,prefix):
 z=np.load(p);X=z[prefix+'state'];T=z[prefix+'profile'][-1,0];f=fixture(X.shape[1],'mixed_seeded');tm,td,ta=table('column_8elements')
 D,V,A,*_=geometry(X,T,f['p'],f['rho'],1,tm,td,ta);C=channels(X,D,V,T,f['dz'],.625)
 rows=[]
 for q in range(2):
  H=C[q].sum(-1);N=X[q,:,:,0];M=X[q,:,:,1]
  for lim in [.2,1.,10.,100.]:
   mask=(N>0)&(H>lim)
   wt=N*mask;wm=M*mask
   ev=(wt[:,:,None]*C[q]).sum((0,1));vals=(wm[:,:,None]*C[q]).sum((0,1))
   rows.append(dict(snapshot=p.stem,phase=q,threshold=lim,nodes=int(mask.sum()),events=ev.tolist(),mass_weighted_hazard=vals.tolist(),small_mixed_event_fraction=float(ev[2]/max(ev.sum(),1e-300)),small_mixed_mass_hazard_fraction=float(vals[2]/max(vals.sum(),1e-300))))
 return rows
all=[]
for p in [*pathlib.Path('../../r20/work/readback/restored/batch/parts').glob('batch-00[12].npz'),*pathlib.Path('parts').glob('short-*.npz')]:
 all+=one(p,p.stem+'-' if 'batch-' in p.name else '')
json.dump(all,open('stiffness-source-0001-results.json','w'),indent=2)
for r in all:
 if r['phase']==1 and r['threshold']==1.:print(r['snapshot'],r['nodes'],r['small_mixed_event_fraction'],r['small_mixed_mass_hazard_fraction'],r['events'])
