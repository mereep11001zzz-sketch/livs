"""Isolate actual virtual-temperature parcel buoyancy from an MSE-only trigger.
Analytical noncondensing displacement only; condensation path explicitly rejected."""
import json,numpy as np
from hydrostatic import RD,RV,CPD,CPV,G,saturation_pressure
c=json.load(open('BUOYANCY-CONTROLS.json'));pl=c['lower_pressure_Pa'];pu=c['upper_pressure_Pa'];tl=c['lower_temperature_K'];k=c['dry_kappa'];p0=100000.
thl=tl*(p0/pl)**k;thu=thl+c['upper_dry_potential_temperature_delta_K'];tu=thu*(pu/p0)**k
eps=RD/RV
def tv(t,r):return t*(1+r/eps)/(1+r)
def rs(t,p):
 e=float(saturation_pressure(t));return eps*e/(p-e)
# matching virtual hydrostatic profile with theta and mixing ratio linear in ln p
gq,gw=np.polynomial.legendre.leggauss(32)
rows=[]
for (rl,ru),expect in zip(c['mixing_ratios_kg_per_kg_dry'],c['expected']):
 x=(gq+1)/2;press=pl*np.exp(x*np.log(pu/pl));theta=thl+(thu-thl)*x;rr=rl+(ru-rl)*x
 t=theta*(press/p0)**k
 dz=287/G*(-np.log(pu/pl))*float(np.sum(gw*tv(t,rr))/2)
 dMSE=1000*(tu-tl)+G*dz+2.5e6*(ru/(1+ru)-rl/(1+rl))
 outs={}
 for mode,kp in [('dry_kappa',k),('mixture_cp',(RD+RV*rl)/(CPD+CPV*rl))]:
    lifted=tl*(pu/pl)**kp;ratio=rl/rs(lifted,pu)
    rb=G*(tv(lifted,rl)/tv(tu,ru)-1)
    # Verify the whole dry adiabatic path is unsaturated, not endpoint only.
    ppath=pl*np.exp(np.linspace(0,np.log(pu/pl),257));tpath=tl*(ppath/pl)**kp
    maxrh=max(rl/rs(t,p) for t,p in zip(tpath,ppath))
    regime='saturated_path_required' if maxrh>=1 else 'buoyant' if rb>0 else 'stable'
    outs[mode]={'parcel_T_at_upper_K':lifted,'parcel_saturation_ratio_at_upper':ratio,'max_path_saturation_ratio':maxrh,'buoyancy_m_s2_if_unsaturated':rb if maxrh<1 else None,'classification':regime,'match':regime==expect}
 row={'r_lower':rl,'r_upper':ru,'T_upper_K':tu,'dz_m':dz,'upper_minus_lower_virtual_theta_K':tv(thu,ru)-tv(thl,rl),'upper_minus_lower_MSE_J_kg':dMSE,'MSE_trigger_unstable':bool(dMSE<0),'expected':expect,'methods':outs}
 rows.append(row)
 print(row)
out={'rows':rows,'all_match':all(v['match'] for x in rows for v in x['methods'].values()),'false_positive_MSE_detected':bool(rows[1]['MSE_trigger_unstable'] and rows[1]['methods']['mixture_cp']['classification']=='stable'),'scope':'No saturated plume or transport closure.'}
open('buoyancy-results.json','w').write(json.dumps(out,indent=2)+'\n')
if not(out['all_match'] and out['false_positive_MSE_detected']):raise SystemExit(1)
