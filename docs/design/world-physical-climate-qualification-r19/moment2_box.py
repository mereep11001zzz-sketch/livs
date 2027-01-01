"""Two quadrature points preserving number, mass, and second moment per bin.
Manufactured box only. Uses bounded representatives; retains second moment as
an independent state in aggregation (not the physical column state).
"""
import numpy as np,math,json
from numba import njit
@njit
def reps(n,m,s,edges):
 B=len(n);N=np.zeros(2*B);M=np.zeros(2*B);bad=0.;res=np.zeros(3)
 for i in range(B):
  if n[i]<=0:continue
  mean=m[i]/n[i];var=s[i]/n[i]-mean*mean
  lo=1. if i==0 else edges[i-1];hi=edges[i]
  if mean<lo-1e-10 or mean>hi+1e-10 or var<-1e-9:bad=max(bad,1.)
  var=max(0.,var);maximum=max(0.,(mean-lo)*(hi-mean))
  if var>maximum+1e-8*max(1.,mean*mean):bad=max(bad,1.)
  var=min(var,maximum)
  if var<=1e-14*max(1.,mean*mean):
   N[2*i]=n[i];M[2*i]=mean
  else:
   sd=np.sqrt(var);left=mean-sd;right=mean+sd
   if left<lo:
    left=lo;right=mean+var/max(mean-lo,1e-300)
   if right>hi:
    right=hi;left=mean-var/max(hi-mean,1e-300)
   if right<=left:bad=max(bad,1.);N[2*i]=n[i];M[2*i]=mean
   else:
    w=(right-mean)/(right-left);N[2*i]=n[i]*w;N[2*i+1]=n[i]*(1-w);M[2*i]=left;M[2*i+1]=right
  res[0]=max(res[0],abs(N[2*i]+N[2*i+1]-n[i])/max(n[i],1e-30))
  res[1]=max(res[1],abs(N[2*i]*M[2*i]+N[2*i+1]*M[2*i+1]-m[i])/max(m[i],1e-30))
  res[2]=max(res[2],abs(N[2*i]*M[2*i]**2+N[2*i+1]*M[2*i+1]**2-s[i])/max(s[i],1e-30))
 return N,M,bad,res
@njit
def stage(n,m,s,edges,h):
 total=n.sum();lam=h*min(1.,.2/max(h*total,1e-300));a=1-lam*total
 nn=n*a;mm=m*a;ss=s*a;N,M,bad,res=reps(n,m,s,edges)
 on=0.;om=0.;os=0.;events=0.;active=np.flatnonzero(N>0)
 for i0 in range(len(active)):
  i=active[i0]
  for j0 in range(i0,len(active)):
   j=active[j0];e=lam*N[i]*N[j]*(.5 if i==j else 1.);mass=M[i]+M[j];events+=e;k=np.searchsorted(edges,mass)
   if k>=len(edges):on+=e;om+=e*mass;os+=e*mass*mass
   else:nn[k]+=e;mm[k]+=e*mass;ss[k]+=e*mass*mass
 return nn,mm,ss,on,om,os,events,bad,res
@njit
def run(edges,h):
 n=np.zeros(len(edges));m=n.copy();s=n.copy();n[0]=1.;m[0]=1.;s[0]=1.
 t=0.;ON=0.;OM=0.;OS=0.;E=0.;bad=0.;R=np.zeros(3);mass=0.;number=0.;neg=0.
 while t<10-1e-12:
  dt=min(h,10-t)
  n1,m1,s1,on,om,os,e,b,r=stage(n,m,s,edges,dt)
  n2,m2,s2,pn,pm,ps,f,c,q=stage(n1,m1,s1,edges,dt)
  n=.5*n+.5*n2;m=.5*m+.5*m2;s=.5*s+.5*s2
  ON+=.5*(on+pn);OM+=.5*(om+pm);OS+=.5*(os+ps);E+=.5*(e+f)
  bad=max(bad,b,c);R=np.maximum(R,np.maximum(r,q));t+=dt
  mass=max(mass,abs(m.sum()+OM-1));number=max(number,abs(n.sum()+ON+E-1));neg=max(neg,max(-n.min(),-m.min(),-s.min()))
 N,M,c,r=reps(n,m,s,edges);return n,m,s,N,M,ON,OM,OS,mass,number,neg,max(bad,c),np.maximum(R,r)
def main():
 from compare_projection import cdf_distance
 k=np.arange(1,257,dtype=float);ref=(5/6)**(k-1)/36
 rows=[];arr={}
 for g in (16,32,64,128):
  edges=np.geomspace(1.00000001,256.00000001,g)
  for h in (1.,.5,.25,.125,.0625):
   n,m,s,N,M,on,om,os,mass,num,neg,bad,res=run(edges,h)
   mask=N>0;x=M[mask];nn=N[mask];key=f'm2g{g}-h{h:g}'
   rows.append(dict(key=key,grid=g,dt=h,N_error=abs(n.sum()-1/6)/(1/6),M2_error=abs(s.sum()-11)/11,mass_ledger_error=mass,number_ledger_error=num,negativity=float(neg),overflow_mass=om,overflow_M2=os,invalid_rep=bad,reconstruction_max=res.tolist(),number_CDF_W1_over_mean=cdf_distance(x,nn,k,ref)/6,mass_CDF_W1_over_mass_weighted_mean=cdf_distance(x,nn*x,k,ref*k)/11))
   for a,y in [('N',n),('M',m),('S',s),('repN',N),('repMass',M),('edges',edges)]:arr[key+'-'+a]=y
 json.dump(rows,open('moment2-results.json','w'),indent=2);np.savez_compressed('moment2-profiles.npz',**arr)
 for r in rows:
  if r['dt']==.0625:print(r)
 print('DONE',len(rows),flush=True)
if __name__=='__main__':main()
