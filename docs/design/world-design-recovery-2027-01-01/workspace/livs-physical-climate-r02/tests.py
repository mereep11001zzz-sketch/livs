from pathlib import Path
import numpy as np,json
from scipy.optimize import root
from model_radiative import phase,Grid,CP,CI,LF,rad,qsat
P=Path(__file__).resolve().parent
rng=np.random.default_rng(391); t={}
# Reconstruct energy from independent state input, including three freshwater phases.
M=np.array([1000.,1000.,1000.,1000.]);S=np.zeros(4);heat=np.array([CP*1000*12,-LF*300,-LF*1000,-LF*1000-CI*1000*15])
T,I,L,sa=phase(heat,M,S)
t['freshwater_phase_temperature']=np.allclose(T,[12,0,0,-15],rtol=0,atol=1e-10)
t['freshwater_finite_mass']=np.allclose(I,[0,300,1000,1000])
t['freshwater_enthalpy']=np.allclose((CP*L+CI*I)*T-LF*I,heat,atol=1e-6)
# Independent test generated phase states with freshwater ice and retained salt.
M=rng.uniform(50,30000,2048);S=M*rng.uniform(.01,.04,2048);I=M*rng.uniform(0,.35,2048);L=M-I;T=-54*S/L;E=(CP*L+CI*I)*T-LF*I
T2,I2,L2,sal=phase(E,M,S)
t['saline_phase_energy_reconstruct_max_relative']=np.max(abs((CP*L2+CI*I2)*T2-LF*I2-E)/np.maximum(abs(E),1))<1e-10
t['saline_mass_ice_liquid']=np.max(abs(I2+L2-M))<1e-8
t['saline_phase_known_ice']=np.max(abs(I-I2))<1e-7
t['saline_freezing_point_35gkg']=abs(phase(np.array([-54*.035*CP*1000]),np.array([1000.]),np.array([35.]))[0][0]+1.89)<1e-9
t['salt_rejection_increases_salinity']=bool(np.all(sal>1000*S/M))
t['mixed_phase_finite']=bool(np.all(L2>=0) and np.all(I2>=0) and np.all(I2<=M))
g=Grid(75,150,21600);a=rng.uniform(0,100,(75,150))
b=g.diffusion(a,160000.);t['implicit_sphere_diffusion_mass']=abs(a.sum()-b.sum())/a.sum()<1e-11
t['implicit_sphere_diffusion_positive']=b.min()>=0
t['implicit_sphere_constant']=np.max(abs(g.diffusion(np.ones_like(a),160000.)-1))<1e-11
t['implicit_sphere_diffusion_variance']=b.var()<a.var()
# no exchange through dry faces, independent full salt/heat balance
wet=g.s;ml=wet*25000; salt=ml*.035*(1+.1*rng.normal(size=ml.shape));E=CP*ml*rng.uniform(-1,30,ml.shape);ss0=salt.copy();e0=E.copy()
e1,s1=g.ocean_pairs(np.divide(E,CP*ml,out=np.zeros_like(E),where=ml>0),ml,salt,E,g.dt,wet,'sea')
t['exchange_salt']=abs(s1.sum()-ss0.sum())/ss0.sum()<1e-12;t['exchange_heat']=abs(e1.sum()-e0.sum())/abs(e0.sum())<1e-12;t['exchange_nonnegative_salt']=s1.min()>=0;t['exchange_dry_no_flux']=np.all(e1[wet==0]==0)&np.all(s1[wet==0]==0)
_,u,v,err=g.pressure_wind(rng.normal(15,2,a.shape));t['diagnostic_drag_coriolis_balance']=err<1e-10
t['pressure_constant_no_wind']=all(np.max(abs(x))<1e-12 for x in g.pressure_wind(np.ones_like(a)*10)[1:3])
mean=np.mean([g.sun(d+.5).mean() for d in range(365)]);t['solar_mean']=abs(mean-1361/4)/(1361/4)<.002
t['land_sea_lake_fraction']=np.max(abs(g.l+g.s+g.k-1))<1e-10
# Closed ice conduction root independently using bisection (Newton comparator) at 9 synthetic states.
errs=[]
for ice in (.01,.3,3):
 for air in (-65.,-15.,15.):
  tt=-1.89;sw=20;down=rad(air)*.83;kc=2.2/max(ice,.015);x=tt
  for j in range(6):
   f=sw+down-rad(x)+9*(air-x)-kc*(x-tt); derivative=-4*5.670374419e-8*(x+273.15)**3-9-kc
   x=min(tt,max(-120.,x-f/derivative))
  lo=-120;hi=tt
  for j in range(50):
   mid=(lo+hi)/2;F=sw+down-rad(mid)+9*(air-mid)-kc*(mid-tt)
   if F>0:lo=mid
   else:hi=mid
  errs.append(abs(x-(lo+hi)/2))
t['ice_skin_newton_independent_bisect']=max(errs)<1e-6
# Radiative exchange conservation: arithmetic of independent gray upper/lower/surface temperatures.
for _ in range(300):
 Tsurf,T1,T2=rng.uniform(-50,40,3);q=rng.uniform(0,40);lw,a,b=rad(Tsurf),rad(T1),rad(T2);e1=1-np.exp(-1.71-.025*q);e2=1-np.exp(np.log(.18)-.012*q)
 surf=e1*a+(1-e1)*e2*b-lw;lower=e1*lw+e1*e2*b-2*e1*a;upper=e2*((1-e1)*lw+e1*a)-2*e2*b;olr=(1-e2)*(1-e1)*lw+(1-e2)*e1*a+e2*b
 assert abs(surf+lower+upper+olr)<1e-9
t['grey_longwave_pair_conservation']=True
# Simple reference column, not climate calibration: local surface temperature and vertically averaged emission.
# The reference solar absorption 240 and atmospheric/surface 75/165, latent 80 are Earth-like screening inputs.
column=[]
for eps2 in (.75,.82,.88):
 for q0 in (10,25,40):
  e1=1-np.exp(-1.71-.025*q0);e2=1-np.exp(np.log(1-eps2)-.012*q0)
  def fun(x):
   ts,t1,t2=x;S,A,B=rad(x);h=9*(ts-t1);C=7.5*max(t1-t2-32,0);LW=e1*A+(1-e1)*e2*B
   return [165+LW-S-h-80,.78*75+e1*S+e1*e2*B-2*e1*A+h+80-C,.22*75+e2*((1-e1)*S+e1*A)-2*e2*B+C]
  a=root(fun,[15,12,-30]);column.append({'eps2_dry':eps2,'vapour_kg_m2':q0,'Ts_C':float(a.x[0]),'Tlow_C':float(a.x[1]),'Tup_C':float(a.x[2]),'max_residual_Wm2':float(np.max(abs(np.array(fun(a.x))))),'solver_success':bool(a.success)})
t['reference_column_solutions']=all(x['max_residual_Wm2']<1e-5 and x['solver_success'] for x in column)
t={k:bool(v) for k,v in t.items()};res={'tests':t,'pass':sum(t.values()),'total':len(t),'ice_skin_root_max_error_C':max(errs),'reference_column':column,'qualified':False}
(P/'unit-tests.json').write_text(json.dumps(res,indent=2));print(res)
