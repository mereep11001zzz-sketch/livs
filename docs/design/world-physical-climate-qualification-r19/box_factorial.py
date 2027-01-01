"""Manufactured constant-kernel Smoluchowski box, no physical fit.
Exact lattice and moving-mean bin projection. Compare product recruitment at
equal two-stage cost, and formal SSPRK2 vs forward Euler. All units normalized.
"""
import numpy as np,math,json,time
from numba import njit
@njit
def stage(n,m,edges,h,law):
 B=len(n);total=n.sum();scale=1.
 # R17 hard 20% budget or R18 exponential parent survival, identical for
 # every populated bin for a constant kernel.
 demand=h*total
 if demand>0:
  if law==0:scale=min(1.,.2/demand)
  else:scale=-math.expm1(-demand)/demand
 lam=h*scale
 nr=n*(1-lam*total);mr=m*(1-lam*total)
 gn=np.zeros(B);gm=np.zeros(B);on=0.;om=0.;events=0.
 active=np.flatnonzero(n>0)
 for a in range(len(active)):
  i=active[a];mi=m[i]/n[i]
  for b in range(a,len(active)):
   j=active[b];mj=m[j]/n[j];ev=lam*n[i]*n[j]*(.5 if i==j else 1.)
   mass=mi+mj;events+=ev
   k=np.searchsorted(edges,mass)
   if k>=B:on+=ev;om+=ev*mass
   else:gn[k]+=ev;gm[k]+=ev*mass
 return nr,mr,gn,gm,on,om,events
@njit
def integrate(edges,h,end,method):
 B=len(edges);n=np.zeros(B);m=np.zeros(B);j=np.searchsorted(edges,1.);n[j]=1.;m[j]=1.
 t=0.;ovN=0.;ovM=0.;evsum=0.;maxmass=0.;maxnum=0.;negative=0.;stages=0
 while t<end-1e-12:
  dt=min(h,end-t)
  if method<=1:
   a,b,c,d,en,em,e=stage(n,m,edges,dt,method);n=a+c;m=b+d;stages+=1
  elif method<=3:
   # Same count rule, same two half stages; only visibility of first generated
   # population to the second half differs.
   a,b,c,d,en,em,e=stage(n,m,edges,.5*dt,0)
   if method==2: # delayed product recruitment
    u,v,w,z,fn,fm,f=stage(a,b,edges,.5*dt,0);n=u+w+c;m=v+z+d
   else: # fresh products in second half
    u,v,w,z,fn,fm,f=stage(a+c,b+d,edges,.5*dt,0);n=u+w;m=v+z
   en+=fn;em+=fm;e+=f;stages+=2
  else:
   a,b,c,d,en,em,e=stage(n,m,edges,dt,0)
   u,v,w,z,fn,fm,f=stage(a+c,b+d,edges,dt,0)
   n=.5*n+.5*(u+w);m=.5*m+.5*(v+z);en=.5*(en+fn);em=.5*(em+fm);e=.5*(e+f);stages+=2
  ovN+=en;ovM+=em;evsum+=e; t+=dt
  maxmass=max(maxmass,abs(m.sum()+ovM-1))
  maxnum=max(maxnum,abs(n.sum()+ovN+evsum-1))
  negative=max(negative,max(0.,-n.min(),-m.min()))
 return n,m,ovN,ovM,evsum,maxmass,maxnum,negative,stages
def projection(edges,end):
 k=np.arange(1,257,dtype=float);tau=end/2;ref=(tau/(1+tau))**(k-1)/(1+tau)**2
 bins=np.searchsorted(edges,k);N=np.bincount(bins,weights=ref,minlength=len(edges));M=np.bincount(bins,weights=ref*k,minlength=len(edges))
 m2=np.sum(np.divide(M*M,N,out=np.zeros_like(M),where=N>0));return N,M,m2,ref
def main():
 rows=[];arrays={};start=time.monotonic()
 for grid in [256,16,32,64,128]:
  edges=np.arange(1,257)+1e-9 if grid==256 else np.geomspace(1.00000001,256.00000001,grid)
  refN,refM,projM2,ref=projection(edges,10.)
  for method in range(5):
   for h in (1.,.5,.25,.125,.0625):
    n,m,on,om,ev,mass,num,neg,stages=integrate(edges,h,10.,method)
    N=n.sum();M2=np.sum(np.divide(m*m,n,out=np.zeros_like(m),where=n>0));key=f'g{grid}-m{method}-h{h:g}'
    r=dict(key=key,grid=grid,method=method,dt=h,stages=stages,number=N,M2=M2,N_error=abs(N-1/6)/(1/6),M2_error=abs(M2-11)/11,projection_M2_error=abs(projM2-11)/11,projected_M2=projM2,PSD_number_L1=np.abs(n-refN).sum()/(1/6),PSD_mass_L1=np.abs(m-refM).sum(),mass_ledger_error=mass,number_ledger_error=num,negativity=neg,overflow_mass=om,overflow_number=on)
    rows.append(r);arrays[key+'-N']=n;arrays[key+'-M']=m;arrays[key+'-refN']=refN;arrays[key+'-refM']=refM;arrays[key+'-edges']=edges
  print('grid',grid,'done',time.monotonic()-start,flush=True)
 json.dump(rows,open('box-results.json','w'),indent=2);np.savez_compressed('box-profiles.npz',**arrays)
 print('DONE',len(rows),time.monotonic()-start,flush=True)
if __name__=='__main__':main()
