import math,json,numpy as np
from scipy.integrate import solve_ivp
from vapor_physics import *
from moving_column import physical_grow,group,edges,proxy
from mixed_column import ent,temp
from sectional import MRAIN,MSNOW
rows=[]
def add(name,**kw):rows.append(dict(name=name,**kw))
# Fixed reservoir, analytical sphere D^2 (Crosbie et al. A5-A7; same
# transport coefficients here to isolate integrator). Independent expression.
for ice in (False,True):
 for T in (253.15,273.15,293.15):
  for p in (60000.,100000.):
   for D in (2e-6,50e-6,1e-3):
    for S in (-.25,0.,.05):
     dens=917. if ice else 1000.;m=math.pi/6*dens*D**3;e=saturation(T,ice)*(1+S)
     mu,dv,ka,rho,L,es,R=props(T,p,e,ice)
     dt=10.
     independent=math.pi*dens/6*max(0.,D**2+8*S*dt/(dens*R))**1.5
     val=evolved_mass(m,growth_coefficient(m,D,0.,T,p,e,ice,1),dt,S) if S else m
     err=abs(val-independent)/max(m,independent,1e-300)
     add('analytic_D2',ice=ice,T=T,p=p,D=D,S=S,expected=independent,actual=val,error=err,passed=bool(err<1e-12))
# Published transport parameterizations compared, not forced to agreement.
for T in (233.15,253.15,273.15,293.15,303.15):
 for p in (50000.,80000.,100000.):
  mu,dv,ka,_,_,_,_=props(T,p,0.,False)
  d_ref=2.11/p*(T/273)**1.94;k_ref=4.39e-3+7.1e-5*T
  add('transport_comparison',T=T,p=p,P3_D=dv,Crosbie_D=d_ref,P3_k=ka,Crosbie_k=k_ref,D_rel=dv/d_ref-1,k_rel=ka/k_ref-1,passed=None)
# Ventilation exact independently calculated from published fit, both regimes.
for x in (0.,.1,1.,1.399,1.4,2.,5.,20.,50.):
 ref=1+.108*x*x if x<1.4 else .78+.308*x
 # choose mu=rho=dv=D=1, V=x^2
 got=ventilation(1.,x*x,1.,1.,1.)
 add('ventilation_fit',x=x,expected=ref,actual=got,error=abs(got-ref),passed=bool(abs(got-ref)<1e-12))
# finite parcel: compare exact energy/vapor coupled reference ODE with
# evolving size and properties. Same sphere, no ventilation, no activation.
for ice in (False,True):
 for initialS in (-.25,.05):
  for diam in (20e-6,400e-6):
   rho=917. if ice else 1000.;T0=258.15 if ice else 288.15;p=85000.;md=1.
   e=saturation(T0,ice)*(1+initialS);v0=EPS*md*e/(p-e)
   m0=math.pi/6*rho*diam**3;N=0.001/m0
   wp=np.zeros((5,1));wp[0,0]=v0;wp[3 if ice else 1,0]=N*m0
   H=float(ent(np.array([md]),wp,np.array([T0]))[0])
   def rhs(t,y):
    mass=max(0.,float(y[0]));v=v0+N*(m0-mass);c=0. if ice else N*mass;i=N*mass if ice else 0.
    T=(H-LOFF*v-IOFF*i)/(CPD*md+CPV*v+CPL*c+CPI*i)
    ev=p*v/(EPS*md+v);R=props(T,p,ev,ice)[-1]
    D=(6*mass/(math.pi*rho))**(1/3)
    return [2*math.pi*D*(ev/saturation(T,ice)-1)/R] if mass>0 else [0.]
   end=30.;ref=max(0.,solve_ivp(rhs,(0,end),[m0],rtol=1e-10,atol=m0*1e-12,max_step=.1).y[0,-1])*N
   for dt in (2.5,1.25,.625,.3125):
    mass=m0*N;v=v0;L=np.zeros(17);diag=np.zeros(5);ov=np.zeros((2,1,8));b=edges(48);X=np.zeros((2,1,len(b),4));q=int(ice)
    X[q,0,np.searchsorted(b,m0),:2]=[N,mass]
    for _ in range(round(end/dt)):
     w=group(X,ov,np.array([v]));T=temp(np.array([md]),w,np.array([H]));D=np.zeros(X.shape[:3]);V=D.copy()
     ns=X[q,0,:,0];ms=X[q,0,:,1];D[q,0]=np.where(ns>0,(6*np.divide(ms,ns,out=np.zeros_like(ms),where=ns>0)/(math.pi*rho))**(1/3),0.)
     # sequential groups are necessary if mass crosses cutoff, same as column
     for large in (False,True):
      w=group(X,ov,np.array([v]));T=temp(np.array([md]),w,np.array([H]));ns=X[q,0,:,0];ms=X[q,0,:,1];D[q,0]=(6*np.divide(ms,ns,out=np.zeros_like(ms),where=ns>0)/(math.pi*rho))**(1/3)
      a=physical_grow(X,ov,b,D,V,q,large,dt,np.array([md]),w,np.array([H]),np.array([p]),T,1,L,diag)[0];v-=a
    total=X[:,:,:,1].sum()+ov[:,:,1].sum()+ov[:,:,5].sum()
    error=abs(total-ref)/.001
    add('finite_parcel',ice=ice,S=initialS,D=diam,dt=dt,reference=ref,actual=total,error_initial=error,water_error=abs(v+total-v0-.001),saturation_cross=diag[3],passed=bool(error<.02 and abs(v+total-v0-.001)<1e-12 and diag[3]<1e-10))
json.dump(rows,open('local-results.json','w'),indent=2)
print('local',len(rows),'pass',sum(r['passed']==True for r in rows),'fail',sum(r['passed']==False for r in rows))
for name in ('analytic_D2','finite_parcel','transport_comparison'):
 a=[r for r in rows if r['name']==name]
 print(name, max(abs(r.get('error',r.get('error_initial',r.get('D_rel',0)))) for r in a))
print('failed', [r for r in rows if r['passed']==False])
