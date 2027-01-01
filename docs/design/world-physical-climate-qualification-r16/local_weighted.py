"""R16 independent fixed-reservoir spectrum and cohort closure tests.
Inputs exactly R15 continuous quantile reference, plus adversarial order
and oscillation. Per-cohort mass evolution analytic, no column physics."""
import numpy as np,json,math
from scipy.special import ndtri
from numba import njit
from moving_column import edges
from weighted_cohorts import add_weighted as add
from vapor_physics import props,saturation
rho=917.;T=258.15;p=85000.;S=-.4;R=props(T,p,saturation(T,True)*(1+S),True)[-1]
x=ndtri((np.arange(100000)+.5)/100000);w=np.full(len(x),1./len(x))
@njit
def pack(m,n,r,v,b,K,order):
 out=np.zeros((len(b)*K,4));ov=np.zeros(8);d=np.zeros(1)
 for i in order:add(out,ov,n[i],m[i],r[i],v[i],b,d)
 return out,ov,d
@njit
def shift(out,b,K,c):
 nxt=np.zeros_like(out);ov=np.zeros(8);d=np.zeros(1);loss=0.
 for j in range(len(out)):
  n,m,r,v=out[j]
  if n<=0 or m<=0:continue
  old=m/n;D=(6*old/(math.pi*rho))**(1/3);D2=D*D+c
  new=math.pi/6*rho*max(0.,D2)**1.5
  frac=min(1.,new/old)
  loss+=r*(1-frac)
  add(nxt,ov,n,new,r/n*frac,v/n*frac,b,d)
 return nxt,ov,d,loss
rows=[];rng=np.random.default_rng(20270101)
for median,sigma in [(20e-6,.35),(200e-6,.5),(1000e-6,.6)]:
 D=median*np.exp(sigma*x);q=math.pi/6*rho*D**3
 good=(D>=.5e-6)&(D<=.008);D=D[good];w0=w[good]/w[good].sum();m=q[good];M0=np.dot(w0,m);M2=np.dot(w0,m*m)
 orders={'forward':np.arange(len(m)),'reverse':np.arange(len(m)-1,-1,-1),'shuffled':rng.permutation(len(m))}
 for B in (32,48,64,96):
  b=edges(B)
  for K in (1,2,4,8):
   for name,order in orders.items():
    X,ov,d=pack(m,w0,np.zeros_like(m),np.zeros_like(m),b,K,order)
    n=X[:,0];mm=np.divide(X[:,1],n,out=np.zeros_like(n),where=n>0)
    assert abs(n.sum()-1)<1e-10 and abs(X[:,1].sum()-M0)/M0<1e-10 and ov[1]==0 and d[0]==0
    mom2=abs(np.dot(n,mm*mm)-M2)/M2
    for frac in (.25,.75,1.,1.5):
     c=-frac*median**2
     target=np.sqrt(np.maximum(0,D*D+c));Nref=w0[target>0].sum();Mref=np.dot(w0,math.pi/6*rho*target**3)/M0
     Y,ov,d,_=shift(X,b,K,c);nn=Y[:,0].sum();mass=Y[:,1].sum()/M0
     rows.append(dict(test='single',median=median,sigma=sigma,fraction=frac,B=B,K=K,order=name,number_reference=Nref,mass_reference=Mref,number_approx=nn,mass_approx=mass,number_abs_error=abs(nn-Nref),mass_abs_error=abs(mass-Mref),M2_relative=mom2,discard=d[0],number_ledger=abs(nn+d[0]-1),overflow=ov[1]))
    # Oscillation with survival boundary: exact individual histories retained.
    for cyc in (2,8,32):
     Y=X.copy();dd=D.copy();alive=np.ones(len(D),bool);Dsum=0.;c=-.75*median**2/cyc
     dl=0.;trace=0.
     for _ in range(cyc):
      for a in (c,-.75*c):
       alive&=(dd*dd+a>0);dd=np.where(alive,np.sqrt(np.maximum(0,dd*dd+a)),0.)
       Y,ov,d,_=shift(Y,b,K,a);dl+=d[0];trace+=ov[1]
     Nref=w0[alive].sum();Mref=np.dot(w0,math.pi/6*rho*dd**3)/M0
     nn=Y[:,0].sum();mass=Y[:,1].sum()/M0
     rows.append(dict(test='oscillation',median=median,sigma=sigma,fraction=cyc,B=B,K=K,order=name,number_reference=Nref,mass_reference=Mref,number_approx=nn,mass_approx=mass,number_abs_error=abs(nn-Nref),mass_abs_error=abs(mass-Mref),M2_relative=mom2,discard=dl,number_ledger=abs(nn+dl-1),overflow=trace))
json.dump(rows,open('local-weighted-results.json','w'),indent=2)
for test in ('single','oscillation'):
 for B in (32,48,64,96):
  for K in (1,2,4,8):
   a=[r for r in rows if r['test']==test and r['B']==B and r['K']==K]
   print(test,B,K,'Nerr',max(r['number_abs_error'] for r in a),'Merr',max(r['mass_abs_error'] for r in a),'M2err',max(r['M2_relative'] for r in a),flush=True)
