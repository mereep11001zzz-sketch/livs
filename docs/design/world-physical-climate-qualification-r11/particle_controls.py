"""Independent solver checks and transport-size sorting controls."""
import json,math
import numpy as np
from scipy.integrate import quad,solve_ivp
from particle_column import exact_self,pair_kernel,diam,transfer,ent,temp,cp,TR,LF,P,fixture,init
rows=[];sort=[]
for N in [1e3,1e5,1e8]:
 for k in [0.,1e-10,1e-7]:
  for t in [1.,40.,600.]:
   dz=10.;expected=N/(1+k*N*t/(2*dz));actual=exact_self(N,k,t,dz)
   ref=solve_ivp(lambda s,y:-k*y*y/(2*dz),(0,t),[N],rtol=1e-11,atol=1e-10).y[0,-1]
   split=exact_self(exact_self(N,k,t/2,dz),k,t/2,dz)
   rows.append(dict(test='constant_collision',N=N,K=k,t=t,relative=abs(actual-expected)/N,ode_error=abs(actual-ref)/N,split_error=abs(actual-split)/N,negative=actual<0))
# Riming single collector population: donor mass and count removed, collector count unchanged.
for tc in [-15.,-5.,-.01,0,5.]:
 for liq in [.0001,.001,.01]:
  for collector in [.0001,.001]:
   md=np.array([1.]);T=np.array([TR+tc]);w=np.array([[.003],[liq],[0.],[collector],[0.]])
   N=np.array([[0.],[1e6],[0.],[100.],[0.]])
   H=ent(md,w,T);C=cp(md,w);old=w.copy();n=N.copy();D=diam(w,N)
   K=pair_kernel(D[1],D[3],0.,.2,.5)
   a=np.minimum(w[1]*(-np.expm1(-K*N[3]*60.)),np.maximum(TR-T,0)*C/LF)
   frac=a/w[1];w[1]-=a;w[3]+=a;N[1]-=n[1]*frac
   T1=temp(md,w,H);C1=cp(md,w)
   expected=TR+(C*(T-TR)+LF*a)/C1
   rows.append(dict(test='riming',T_C=tc,liq=liq,ice=collector,transfer=float(a[0]),T_after=float(T1[0]),temperature_error=float(abs(T1-expected)[0]),water_error=float(abs(w.sum()-old.sum())),collector_count_error=float(abs(N[3]-n[3])[0]),donor_number_error=float(abs(N[1]-n[1]*(1-frac))[0])))
# Uniform 1000-m layer, exponential PSD with inverse scale L; constant speeds with b=0 and WSM6 powers.
# x=D/L. Number PDF exp(-x), normalized mass PDF x^3 exp(-x)/6.
for species,a,b,L in [('rain',841.9,.8,.0005),('snow',11.72,.41,.0007),('constant',5.,0.,.0005)]:
 for t in [10.,40.,120.,300.]:
  v=lambda x:a*(L*x)**b
  vm=a*L**b*math.gamma(4+b)/6;vn=a*L**b*math.gamma(1+b)
  frac=lambda x:min(v(x)*t/1000,1.)
  refN=quad(lambda x:frac(x)*math.exp(-x),0,60,epsabs=1e-11)[0]
  refM=quad(lambda x:frac(x)*math.exp(-x)*x**3/6,0,60,epsabs=1e-11)[0]
  for bins in [100,400,1600]:
   x=(np.arange(bins)+.5)*40/bins;w=np.exp(-x);m=x**3*w
   f=np.minimum(a*(L*x)**b*t/1000,1)
   sort.append(dict(species=species,t=t,bins=bins,v_mass=vm,v_number=vn,ref_mass=refM,ref_number=refN,section_mass=float(np.dot(m,f)/m.sum()),section_number=float(np.dot(w,f)/w.sum()),same_speed_number=min(vm*t/1000,1),moment_mass=min(vm*t/1000,1),moment_number=min(vn*t/1000,1)))
json.dump(dict(local=rows,sorting=sort),open('particle-controls.json','w'),indent=2)
print('local',len(rows),'sorting',len(sort),'ODE max',max(x.get('ode_error',0) for x in rows),'rim temp max',max(x.get('temperature_error',0) for x in rows))
for row in sort:
 if row['t']==40 and row['bins']==1600:print(row)
