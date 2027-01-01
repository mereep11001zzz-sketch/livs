"""BOMEX/RICO initial profiles: ideal warm parcel with fractional mixing, separate from full LES."""
import numpy as np,json
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from parcel import *
# JSON does not accept leading decimals
profiles=json.load(open('PROFILE-INPUTS.json'))
def interp(pts,z):a=np.array(pts);return np.interp(z,a[:,0],a[:,1])
def environment(cfg,z):
 theta=lambda y:interp(cfg['theta_points_m_K'],y)
 r=lambda y:interp(cfg['specific_water_points_m_kgkg'],y)/(1-interp(cfg['specific_water_points_m_kgkg'],y))
 def deriv(y,v):
  p=v[0];t=theta(y)*(p/PREF)**(RD/CPD);return [-G*p/(RD*density_T(t,r(y)))]
 p=solve_ivp(deriv,(0,float(z[-1])),[cfg['surface_pressure_Pa']],t_eval=z,rtol=1e-10,atol=1e-8).y[0]
 T=theta(z)*(p/PREF)**(RD/CPD);rv=r(z)
 return p,T,rv
def state_for_T(T,p,rt):v=min(rt,float(rs(T,p)));return v,rt-v
def lift(T,rv,rl,p0,p1):
 rt=rv+rl;s0=entropy(T,p0,rv,rl)
 def f(t):v,l=state_for_T(t,p1,rt);return entropy(t,p1,v,l)-s0
 t=brentq(f,250.,max(T+1,300.),xtol=1e-10);v,l=state_for_T(t,p1,rt)
 return t,v,l,abs(f(t))
def mix(T,rv,rl,Te,re,p1,f):
 ht=(1-f)*H(T,rv,rl)+f*H(Te,re,0.);rt=(1-f)*(rv+rl)+f*re
 def fn(t):v,l=state_for_T(t,p1,rt);return H(t,v,l)-ht
 t=brentq(fn,250.,340.,xtol=1e-11);v,l=state_for_T(t,p1,rt)
 return t,v,l,abs(fn(t))/max(abs(ht),1),abs(v+l-rt)
rows=[];arr={}
for name in ['BOMEX','RICO']:
 cfg=profiles[name]
 for dz in profiles['diagnostic']['step_m']:
  z=np.arange(0,cfg['top_m']+dz/2,dz,dtype=float);p,te,re=environment(cfg,z)
  for eps in profiles['diagnostic']['entrainment_per_m']:
   T=te[0]+profiles['diagnostic']['surface_warm_perturbation_K'];rv=re[0];rl=0.
   b=G*(density_T(T,rv,rl)/density_T(te[0],re[0])-1)
   data=[[z[0],p[0],te[0],re[0],T,rv,rl,b]];maxS=maxH=maxW=0.;ke=.5*profiles['diagnostic']['initial_upward_speed_m_s']**2;stop=None
   for i in range(1,len(z)):
    T,rv,rl,serr=lift(T,rv,rl,p[i-1],p[i]);maxS=max(maxS,serr)
    T,rv,rl,herr,werr=mix(T,rv,rl,te[i],re[i],p[i],-np.expm1(-eps*dz));maxH=max(maxH,herr);maxW=max(maxW,werr)
    bn=G*(density_T(T,rv,rl)/density_T(te[i],re[i])-1)
    if stop is None:
     ke+=.5*(b+bn)*dz
     if ke<=0:stop=z[i]
    b=bn;data.append([z[i],p[i],te[i],re[i],T,rv,rl,b])
   a=np.array(data);cl=np.where(a[:,6]>1e-7)[0];cloudbase=float(z[cl[0]]) if len(cl) else None
   cloudtop=float(z[cl[-1]]) if len(cl) else None
   key=f'{name}-{dz}-{eps}';arr[key]=a
   rows.append({'profile':name,'dz_m':dz,'eps_m_inv':eps,'cloud_base_m':cloudbase,'conditional_cloud_top_m':cloudtop,'max_cloud_gkg_dry':float(a[:,6].max()*1000),'parcel_max_B_m_s2':float(a[:,7].max()),'parcel_min_B_m_s2':float(a[:,7].min()),'ballistic_stop_m':None if stop is None else float(stop),'max_entropy_root_error':float(maxS),'max_mixing_H_rel_error':float(maxH),'max_mixing_water_error':float(maxW),'pass_local_ledgers':bool(maxH<1e-10 and maxW<1e-12 and maxS<1e-6)})
   print(rows[-1],flush=True)
np.savez_compressed('profile-plumes.npz',**arr)
open('profile-results.json','w').write(json.dumps({'rows':rows,'scope':'Conditional trajectories on published initial profiles, NOT forced LES or precipitation comparison.'},indent=2)+'\n')
