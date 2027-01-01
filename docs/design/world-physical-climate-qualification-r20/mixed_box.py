"""Actual R20 add()/closure in a manufactured mixed-composition constant kernel.
For additive per-particle attributes (m,r,v), first moments constant, second
and cross moments dM_ab/dt=K*M_a*M_b. Independent analytic reference, no
vapor exchange/fallout. Forward Euler same 20% cap and equal work.
"""
import json,numpy as np
from numba import njit
from moving_column import add
from representative import moments
@njit
def integrate(g,h,mode,mixed):
 b=np.geomspace(1.00000001,256.00000001,g)*1e-9
 X=np.zeros((g*2,4));ov=np.zeros(54 if mode else 8);discard=np.zeros(1)
 masses=np.array([1.,2.,3.])*1e-9;nn=np.array([.4,.35,.25]);rr=np.array([0.,.8,2.4])*1e-9 if mixed else np.zeros(3);vv=rr/np.array([200.,350.,800.])
 for j in range(3):add(X,ov,nn[j],masses[j],rr[j],vv[j],b,discard)
 init=moments(X);E=0.;t=0.;maxmass=0.;maxn=0.;cap_count=0
 while t<10-1e-12:
  dt=min(h,10-t);old=X.copy();N=old[:,0].sum();sc=min(1.,.2/max(dt*N,1e-300));lam=dt*sc
  if sc<1.:cap_count+=1
  X*=1-lam*N
  active=np.flatnonzero(old[:,0]>0)
  for a in range(len(active)):
   i=active[a]
   for j0 in range(a,len(active)):
    j=active[j0];ni=old[i,0];nj=old[j,0];e=lam*ni*nj*(.5 if i==j else 1.)
    prop=old[i,1:]/ni+old[j,1:]/nj;E+=e
    add(X,ov,e,prop[0],prop[1],prop[2],b,discard)
  t+=dt
  maxmass=max(maxmass,abs(X[:,1].sum()+ov[1]+ov[5]-init[1])/init[1]);maxn=max(maxn,abs(X[:,0].sum()+ov[0]+ov[4]+E-init[0]-discard[0]))
 return X,ov,init,moments(X),maxmass,maxn,cap_count
def main():
 rows=[];arr={}
 for mixed in (False,True):
  for g in (16,32,64,128):
   for h in (.25,.125,.0625):
    for mode in (0,1):
     X,ov,ini,y,wm,wn,cl=integrate(g,h,mode,mixed)
     ref=ini.copy();ref[0]=1/6
     ref[4:]=ini[4:]+10*np.array([ini[1]**2,ini[1]*ini[2],ini[1]*ini[3],ini[2]**2,ini[3]**2,ini[2]*ini[3]])
     rel=np.abs(y-ref)/np.maximum(np.abs(ref),1e-300);key=f'm{int(mixed)}-g{g}-h{h:g}-rep{mode}'
     rows.append(dict(key=key,mixed=mixed,grid=g,dt=h,representation=mode,actual=y.tolist(),reference=ref.tolist(),errors=rel.tolist(),mass_ledger=wm,number_ledger=wn,cap_count=cl,closure_diag=ov[8:].tolist() if mode else []))
     arr[key+'-state']=X;arr[key+'-overflow']=ov
 json.dump(rows,open('mixed-box-results.json','w'),indent=2);np.savez_compressed('mixed-box-profiles.npz',**arr)
 for r in rows:
  if r['mixed'] and r['dt']==.0625:print(r['key'],r['errors'][4:],flush=True)
 print('DONE',len(rows),flush=True)
if __name__=='__main__':main()
