"""R10 finite volume water, phase enthalpy and water gravitational potential ledger.
Fixed pressure/geometry/dry air. Explicit rates are research candidates, not tuned.
No dynamics, nucleation statistics, graupel or cloud fraction.
"""
import json,sys,math
import numpy as np
from r08_hydrostatic import G,CPD,CPV,CPL,TR,LOFF,RD,RV,saturation_pressure
CPI=2106.;LF=333700.;IOFF=(CPL-CPI)*TR-LF;EPS=RD/RV
F=json.load(open('MIXED-INPUTS.json'));K=F['rates']
def es(T,ice=False):
 if not ice:return saturation_pressure(T)
 return 611.21*np.exp((LOFF-IOFF)/RV*(1/TR-1/T)+(CPV-CPI)/RV*np.log(T/TR))
def sat(T,p,ice=False):
 e=es(T,ice);return EPS*e/(p-e)
def cp(md,w):
 v,c,r,i,s=w
 return CPD*md+CPV*v+CPL*(c+r)+CPI*(i+s)
def ent(md,w,T):return cp(md,w)*T+LOFF*w[0]+IOFF*(w[3]+w[4])
def temp(md,w,H):return (H-LOFF*w[0]-IOFF*(w[3]+w[4]))/cp(md,w)
def fixture(n,case):
 dz=F['column_height_m']/n;z=(np.arange(n)+.5)*dz
 p=100000*np.exp(-z/8500);sh=np.exp(-.5*((z-2100)/280.)**2)
 T=268.-.004*z
 if case=='warm_cloud':T=296.-.004*z
 if case=='warm_nose_snow':T=279.-.006*z+3*np.exp(-.5*((z-550)/350.)**2)
 if case=='homogeneous_cold':T=232.-.001*z
 rh=.8+0.*z
 r=np.zeros((5,n))
 if case in ('warm_cloud','supercooled_unseeded','mixed_seeded','homogeneous_cold'):
  rh=.65+.35*np.minimum(1.,sh*12)
  r[1]=.0016*sh
  if case=='mixed_seeded':r[3]=.00015*sh
 if case in ('cold_snow','warm_nose_snow','dry_snow'):
  r[4]=.002*sh;rh=(.95 if case!='dry_snow' else .4)+0.*z
 r[0]=rh*sat(T,p,case in ('cold_snow','dry_snow'))
 e=p*r[0]/(EPS+r[0]);rho=(p-e)/(RD*T);md=rho*dz;w=r*md
 return dict(z=z,dz=dz,p=p,rho=rho,md=md,w=w,T=T,H=ent(md,w,T))
def vapor_transfer(md,w,H,p,j,tau,dt,allow_new=False):
 T=temp(md,w,H);ice=(j>=3);sv=sat(T,p,ice);delta=w[0]-md*sv
 # Thermodynamic feedback: finite condensation warms, increasing equilibrium vapor.
 latent=(LOFF+(CPV-CPL)*T) if not ice else (LOFF-IOFF+(CPV-CPI)*T)
 ds=(sat(T+.001,p,ice)-sat(T-.001,p,ice))/.002
 target=delta/(1+md*ds*latent/cp(md,w))
 positive=np.where((w[j]>1e-14)|allow_new,np.maximum(target,0),0)
 amt=np.clip((positive+np.minimum(target,0))*(-np.expm1(-dt/tau)),-w[j],w[0])
 # Enforce actual saturation not crossed on local solve, independent of linearization.
 T0=T; v0=w[0].copy();a=amt.copy()
 for _ in range(6):
  w[0]=v0-a;w[j]+=a
  t=temp(md,w,H);res=w[0]-md*sat(t,p,ice)
  overshoot=(a*res< -1e-15)
  w[j]-=a;w[0]=v0
  if not np.any(overshoot):break
  a=np.where(overshoot,a*.5,a)
 w[0]-=a;w[j]+=a
 return a
def micro(md,w,H,p,dt,ledger):
 # Sequential finite-rate tendency; convergence checked, no instantaneous mixed equilibrium.
 d=vapor_transfer(md,w,H,p,1,K['liquid_relax_s'],dt,True)
 ledger['cond']+=np.maximum(d,0).sum();ledger['liquid_evap']+=np.maximum(-d,0).sum()
 d=vapor_transfer(md,w,H,p,3,K['ice_relax_s'],dt)
 ledger['ice_dep']+=np.maximum(d,0).sum();ledger['ice_sub']+=np.maximum(-d,0).sum()
 d=vapor_transfer(md,w,H,p,4,K['snow_relax_s'],dt)
 ledger['snow_dep']+=np.maximum(d,0).sum();ledger['snow_sub']+=np.maximum(-d,0).sum()
 d=vapor_transfer(md,w,H,p,2,120.,dt)
 ledger['rain_evap']+=np.maximum(-d,0).sum()
 T=temp(md,w,H);f=(T<K['homogeneous_freeze_threshold_K'])*(-np.expm1(-dt/K['homogeneous_freeze_s']))
 for j,k in [(1,3),(2,4)]:
  amt=w[j]*f;w[j]-=amt;w[k]+=amt;ledger['freeze']+=amt.sum()
 # Phase conversion consumes sensible heat and is limited to freezing point.
 for j,k in [(3,1),(4,2)]:
  T=temp(md,w,H);available=np.maximum(T-TR,0)*cp(md,w)/LF
  amt=np.minimum(available,w[j]*(-np.expm1(-dt*np.maximum(T-TR,0)/K['melt_s_K'])))
  w[j]-=amt;w[k]+=amt;ledger['melt']+=amt.sum()
 a=np.maximum(w[3]-md*K['snow_threshold_kg_per_kg_dry'],0)*(-np.expm1(-dt/K['cloud_ice_to_snow_s']))
 w[3]-=a;w[4]+=a;ledger['aggregate']+=a.sum()
 a=np.maximum(w[1]-md*K['cloud_rain_threshold_kg_per_kg_dry'],0)*(-np.expm1(-dt/K['cloud_to_rain_s']))
 w[1]-=a;w[2]+=a;ledger['auto_rain']+=a.sum()
def face_out(x,cf,scheme):
 if scheme=='donor':return cf*x
 # limited piecewise linear face average flux in downward travel, nonnegative.
 a=x-np.r_[x[0],x[:-1]];b=np.r_[x[1:],0.]-x
 sl=np.where(a*b>0,np.sign(a)*np.minimum(np.minimum(2*abs(a),2*abs(b)),.5*abs(a+b)),0.)
 return np.clip(cf*(x-.5*(1-cf)*sl),0.,x)
def terminal(md,w,T,dz,j,model):
 if model=='constant':return np.full_like(md,{2:K['rain_fall_m_s'],3:K['ice_fall_m_s'],4:K['snow_fall_m_s']}[j])
 if j==3:return np.full_like(md,K['ice_fall_m_s'])
 rho=md/dz;size_mass=w[j]/dz
 if j==2:a,b,n0,rhop,limit=841.9,.8,8e6,1000.,8e4
 else:a,b,n0,rhop,limit=11.72,.41,2e6*np.clip(np.exp(.12*(TR-T)),1.,1e11/2e6),100.,1e5
 inv=np.where(w[j]/md>1e-9,(size_mass/(np.pi*rhop*n0))**.25,1./limit)
 return a*math.gamma(4+b)/6*inv**b*np.sqrt(1.225/rho)*(w[j]>0)
def simulate(n,case,dtcap,scheme='TVD',velocity='moment'):
 f=fixture(n,case);md=f['md'];w=f['w'].copy();H=f['H'].copy();p=f['p'];z=f['z'];dz=f['dz'];duration=F['duration_s']
 iniW=w.sum();iniE=(H+G*z*w.sum(axis=0)).sum();ground=np.zeros(5);eg=0.;t=0.;hist=[];profiles=[];maxW=maxE=0.;minmass=1e99
 ledger={k:0. for k in ['cond','liquid_evap','ice_dep','ice_sub','snow_dep','snow_sub','rain_evap','freeze','melt','aggregate','auto_rain','fall_heat']}
 def rec():
  hist.append([t,*w.sum(axis=1),*ground,temp(md,w,H)[0]])
  profiles.append(np.vstack([w/md,temp(md,w,H)]))
 rec();nextout=60
 while t<duration-1e-9:
  dt=min(dtcap,.40*dz/max(K['rain_fall_m_s'],max(np.max(terminal(md,w,temp(md,w,H),dz,j,velocity)) for j in [2,3,4])),duration-t,nextout-t)
  micro(md,w,H,p,dt,ledger)
  T=temp(md,w,H)
  for j,vel,heatcap,off in [(2,K['rain_fall_m_s'],CPL,0.),(3,K['ice_fall_m_s'],CPI,IOFF),(4,K['snow_fall_m_s'],CPI,IOFF)]:
   vel=terminal(md,w,T,dz,j,velocity);assert np.max(dt*vel/dz)<.50001
   a=face_out(w[j],dt*vel/dz,scheme);en=(heatcap*T+off)*a
   w[j]-=a;H-=en;w[j,:-1]+=a[1:];H[:-1]+=en[1:]+G*dz*a[1:]
   ground[j]+=a[0];eg+=en[0]+G*z[0]*a[0];ledger['fall_heat']+=G*dz*a[1:].sum()
  t+=dt
  maxW=max(maxW,abs(w.sum()+ground.sum()-iniW)/max(iniW,1e-30))
  maxE=max(maxE,abs((H+G*z*w.sum(axis=0)).sum()+eg-iniE)/abs(iniE));minmass=min(minmass,w.min())
  if minmass<-1e-13 or not np.isfinite(H).all():raise RuntimeError('invalid state')
  if t>=nextout-1e-9:rec();nextout+=60
 row=dict(n=n,case=case,dtcap=dtcap,scheme=scheme,velocity=velocity,initial_water=float(iniW),initial_phase=f['w'].sum(axis=1).tolist(),final_phase=w.sum(axis=1).tolist(),ground=ground.tolist(),ground_total=float(ground.sum()),max_water_relative=float(maxW),max_energy_relative=float(maxE),minmass=float(minmass),ledger={k:float(v) for k,v in ledger.items()})
 return row,np.array(hist),np.array(profiles)
def local_controls():
 rows=[]
 for T in [253.15,263.15,268.15]:
  for seed in [0.,.0001]:
   for rh in [.65,1.,1.05]:
    md=np.array([1.]);p=np.array([80000.]);w=np.array([[rh*sat(T,p)[0]],[.0015],[0.],[seed],[0.]])
    H=ent(md,w,np.array([T]));w0=w.copy();out=[]
    for k in range(300):
     a=vapor_transfer(md,w,H,p,1,20,2.,True);b=vapor_transfer(md,w,H,p,3,90,2.)
     if k%10==0:out.append([k*2,*w[:,0],temp(md,w,H)[0]])
    rows.append(dict(T=T,seed=seed,RH_water=rh,initial=w0[:,0].tolist(),final=w[:,0].tolist(),finalT=float(temp(md,w,H)[0]),water_abs_error=float(abs(w.sum()-w0.sum())),H_abs_error=float(abs(ent(md,w,temp(md,w,H))[0]-H[0])),history=out))
 return rows
if __name__=='__main__':
 rows=[];arr={}
 for case in F['cases']:
  for n,dt in [(40,10),(80,10),(160,10),(80,5),(80,2.5)]:
   row,h,p=simulate(n,case,dt);rows.append(row);key=f'{case}-{n}-{dt}';arr[key+'-hist']=h;arr[key+'-prof']=p
   print(key,'ground',row['ground_total'],'melt',row['ledger']['melt'],'water',row['max_water_relative'],'energy',row['max_energy_relative'],flush=True)
 loc=local_controls();np.savez_compressed('mixed-profiles.npz',**arr)
 json.dump(dict(rows=rows,local_controls=loc),open('mixed-results.json','w'),indent=2)
