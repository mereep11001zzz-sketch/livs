"""Mass-and-number preserving linear two-pivot deposition, same constant kernel.
Independent projected analytic reference. Fixed pivots may introduce artificial
variance; no adoption without moment and distribution checks."""
import numpy as np,math,json,time
from numba import njit
@njit
def stage(n,p,h,law):
 B=len(n);total=n.sum();d=h*total;sc=min(1.,.2/d) if d>0 else 1.
 if law==1 and d>0:sc=-math.expm1(-d)/d
 lam=h*sc;nr=n*(1-lam*total);g=np.zeros(B);on=0.;om=0.;events=0.
 active=np.flatnonzero(n>0)
 for a in range(len(active)):
  i=active[a]
  for b in range(a,len(active)):
   j=active[b];ev=lam*n[i]*n[j]*(.5 if i==j else 1.);mass=p[i]+p[j];events+=ev
   k=np.searchsorted(p,mass)
   if k>=B:on+=ev;om+=ev*mass
   elif k==0:g[0]+=ev
   else:
    w=(mass-p[k-1])/(p[k]-p[k-1]);g[k]+=ev*w;g[k-1]+=ev*(1-w)
 return nr,g,on,om,events
@njit
def run(p,h,method):
 n=np.zeros(len(p));n[0]=1.;t=0.;ON=0.;OM=0.;E=0.;mass=0.;number=0.;negative=0.;stages=0
 while t<10-1e-12:
  dt=min(h,10-t)
  if method<=1:
   a,b,on,om,e=stage(n,p,dt,method);n=a+b;stages+=1
  elif method<=3:
   a,b,on,om,e=stage(n,p,dt*.5,0)
   c,d,fn,fm,f=stage(a if method==2 else a+b,p,dt*.5,0)
   n=c+d+b if method==2 else c+d
   on+=fn;om+=fm;e+=f;stages+=2
  else:
   a,b,on,om,e=stage(n,p,dt,0);c,d,fn,fm,f=stage(a+b,p,dt,0)
   n=.5*n+.5*(c+d);on=.5*(on+fn);om=.5*(om+fm);e=.5*(e+f);stages+=2
  t+=dt;ON+=on;OM+=om;E+=e
  mass=max(mass,abs((n*p).sum()+OM-1));number=max(number,abs(n.sum()+ON+E-1));negative=max(negative,-n.min())
 return n,ON,OM,E,mass,number,negative,stages
def project(p,k,n):
 z=np.zeros(len(p))
 for mass,nn in zip(k,n):
  j=np.searchsorted(p,mass)
  if j==0:z[0]+=nn
  elif j>=len(p):assert mass<=p[-1]+1e-8;z[-1]+=nn
  else:
   w=(mass-p[j-1])/(p[j]-p[j-1]);z[j]+=nn*w;z[j-1]+=nn*(1-w)
 return z
def main():
 rows=[];arrays={};k=np.arange(1,257);ref=(5/6)**(k-1)/36
 for g in [16,32,64,128]:
  p=np.geomspace(1,256,g);refN=project(p,k,ref);refM2=(refN*p*p).sum()
  for method in range(5):
   for h in (1.,.5,.25,.125,.0625):
    n,on,om,ev,mass,num,neg,stages=run(p,h,method);N=n.sum();M2=(n*p*p).sum();key=f'p{g}-m{method}-h{h:g}'
    rows.append(dict(key=key,grid=g,method=method,dt=h,stages=stages,number=N,M2=M2,N_error=abs(N-1/6)/(1/6),M2_error=abs(M2-11)/11,projection_M2_error=abs(refM2-11)/11,projected_M2=refM2,PSD_number_L1=np.abs(n-refN).sum()/(1/6),PSD_mass_L1=np.abs((n-refN)*p).sum(),mass_ledger_error=mass,number_ledger_error=num,negativity=neg,overflow_mass=om,overflow_number=on))
    arrays[key+'-N']=n;arrays[key+'-M']=n*p;arrays[key+'-refN']=refN;arrays[key+'-refM']=refN*p;arrays[key+'-pivots']=p
  print('pivot',g,'done',flush=True)
 json.dump(rows,open('pivot-results.json','w'),indent=2);np.savez_compressed('pivot-profiles.npz',**arrays);print('DONE',len(rows),flush=True)
if __name__=='__main__':main()
