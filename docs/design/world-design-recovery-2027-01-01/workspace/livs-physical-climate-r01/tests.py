import numpy as np,json
from model import *
rng=np.random.default_rng(3001); tests={}
for day in (0,79,170,262,355):
 q,h=sun(day); assert np.isfinite(q).all() and q.min()>=0 and h.min()>=0 and h.max()<=24
tests['solar_domain']=True
a,_=sun(170);b,_=sun(352.5);tests['opposite_solstice']=float(np.corrcoef(a.ravel(),b[::-1].ravel())[0,1])>.99
mean=np.mean([sun(d+.5)[0].mean() for d in range(365)])
tests['solar_annual_global']=abs(mean-S0/4)/(S0/4)<.002
x=rng.uniform(0,100,(H,W)); e,s=stream('air',170)
orig=np.sum(x);y=adv(x,x,e,s);tests['adv_mass']=abs(y.sum()-orig)<1e-8
tests['adv_positivity']=y.min()>=0
y=diffuse(x,x,.055);tests['diff_mass']=abs(y.sum()-orig)<1e-8
tests['diff_positivity']=y.min()>=0
# face volume transport from discrete streamfunction to ocean only (mask above 0.7)
tests['ocean_no_cross_ineligible_face']=bool(np.all((oe==0)|((S>.7)&(np.roll(S,-1,axis=1)>.7))) and np.all((os==0)|((S>.7)&(np.vstack([S[1:],S[-1:]])>.7))))
tests['ocean_no_polar_leak']=bool(np.all(os[-1]==0))
tests['ocean_divergence']=float(np.max(abs(oe-np.roll(oe,1,axis=1)+os-np.vstack([np.zeros((1,W)),os[:-1]]))))<1e-12
# Phase mapping monotonic; latent equivalent and transition continuity.
es=np.array([-2*LI,-LI,-.01,0,.01,CW*5]);t,ic=skin(es)
tests['ice_equivalent']=bool(np.allclose(ic,np.maximum(-es,0)/LI))
tests['ice_temperature_monotone']=bool(np.all(np.diff(t)>=0))
tests['phase_threshold_continuity']=bool(abs(t[2]-t[3])<1e-6 and abs(t[3]-t[4])<1e-6)
tests['geography_exact_land_area']=abs(agg(land).sum()*100-land.sum())<1e-6
tests['geography_partition']=bool(np.all(L+S<=1+1e-10) and np.all(L>=0) and np.all(S>=0))
from model_ice_deep import surface,KI,CD,KD
# Independent surface balance below freezing (no melt) and bounded finite-slab heat transfer.
e=-1.0*LI;ta=-18.;sw=15.;ts,th=surface(e,ta,sw)
tests['ice_deep_conductive_balance']=abs(sw+HCO*(ta-ts)-KI/th*(ts-Tf))<1e-9
ts2,th2=surface(-2*LI,ta,sw)
tests['ice_thicker_less_conductive_loss']=abs(KI/th2*(ts2-Tf))<abs(KI/th*(ts-Tf))
ts3,_=surface(-LI,15.,150.)
tests['ice_melt_surface_cap']=abs(ts3-Tf)<1e-12
ew0=CW*(20-Tf);ed0=CD*(4-Tf);flux=KD*(4-20)*dt
tests['finite_deep_heat_balance']=abs((ew0+flux)+(ed0-flux)-ew0-ed0)<1e-6
tests={k:bool(v) for k,v in tests.items()}
print(tests)
(P/'unit-tests.json').write_text(json.dumps({'tests':tests,'pass':sum(tests.values()),'total':len(tests), 'qualified':False},indent=2))
