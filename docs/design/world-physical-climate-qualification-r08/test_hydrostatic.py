import numpy as np,json
from hydrostatic import *
rows=[];checks={}
def ck(k,v):checks[k]=bool(v)
# EXACT R07 representative pressures for dry 3-layer comparison; matched constants,
# p_top=0 is analytic dry ideal only. Separate 100 Pa lid tests below.
md=np.array([4000.,4000.,2200.]);z=np.zeros_like(md);p=interfaces(md,0.);pm=.5*(p[:-1]+p[1:]);cpd=1000.;rd=287.;k=rd/cpd
for ts in (260.,288.,305.):
 for slope in (0.,.8,1.,1.2):
    T=ts*(pm/p[0])**(k*slope);theta=T/(pm/PREF)**k
    H=from_theta(md,theta,0.,cpd=cpd,rd=rd);d=diagnose(md,z,z,H,0.,cpd,rd)
    H2=dry_adjust(md,H,0.,cpd,rd);d2=diagnose(md,z,z,H2,0.,cpd,rd)
    e=float(abs((H2-H).sum())/H.sum());err=float(abs(d['energy_closure'])/H.sum())
    expect='unstable' if slope>1 else 'neutral' if slope==1 else 'stable'
    ex=bool(np.max(abs(H2-H))/H.sum()>1e-12)
    ok=ex==(slope>1) and np.min(np.diff(d2['theta']))>=-1e-10 and e<1e-12 and err<1e-12
    ck(f'R07_matched_{ts}_{slope}',ok)
    rows.append({'category':'R07_matched','surface_T_K':ts,'slope':slope,'expected':expect,'before_theta_K':theta.tolist(),'after_theta_K':d2['theta'].tolist(),'before_zmid_m':d['zmid'].tolist(),'after_zmid_m':d2['zmid'].tolist(),'mixing':ex,'energy_relative':e,'hydrostatic_relative':err})
# Hydrostatic analytical dry uniform theta under different pressures and grid sizes,
# warm and cold profiles, finite lid pressure identity. Compare exact whole-column top.
for n in [3,12,60]:
 for lid in [100.,1000.,10000.]:
  for th in [265.,290.,315.]:
    md=np.full(n,10000/n);z=np.zeros(n);theta=np.full(n,th)
    H=from_theta(md,theta,lid);d=diagnose(md,z,z,H,lid)
    phi_exact=CPD*th*((d['p'][0]/PREF)**(RD/CPD)-(lid/PREF)**(RD/CPD))
    phi_err=abs(d['phi'][-1]-phi_exact)/phi_exact
    er=abs(d['energy_closure'])/H.sum()
    ck(f'analytic_{n}_{lid}_{th}',phi_err<1e-12 and er<1e-12 and np.max(abs(d['theta']-theta))<1e-10)
    rows.append({'category':'analytic_hydrostatic','layers':n,'lid_Pa':lid,'theta_K':th,'p_surface_Pa':float(d['p'][0]),'height_top_m':float(d['z'][-1]),'height_rel_error':float(phi_err),'energy_relative':float(er)})
# H fixed: gravity pressure responds to added water. Constant-composition layers
# are not saturated parcel profiles; verify exact integral including liquid/vapor.
for n in [3,12,60]:
 for w in [.001,.01,.03]:
    md=np.full(n,10000/n);mv=md*w*.7;ml=md*w*.3;theta=np.linspace(295,325,n)
    H=from_theta(md,theta,100.,mv,ml);d=diagnose(md,mv,ml,H,100.)
    e=abs(d['energy_closure'])/H.sum()
    ck(f'moist_hydrostatic_{n}_{w}',e<1e-12 and np.all(np.diff(d['z'])>0) and np.max(abs(d['theta']-theta))<1e-10 and abs(d['p'][0]-(100+G*(md+mv+ml).sum()))<1e-8)
    rows.append({'category':'moist_hydrostatic','layers':n,'water_mix':w,'height_top_m':float(d['z'][-1]),'energy_relative':float(e),'surface_p_Pa':float(d['p'][0])})
# Same dry, same total water, energy-controlled liquid phase equilibrium; separate warm cells.
for p0 in [60000.,90000.,100000.]:
 for temp in [265.,285.,305.]:
  for rh in [.5,1.5]:
    md=1000.;vs=float(saturation_mass(md,temp,p0));mv=vs*rh;ml=0.
    H=(CPD*md+CPV*mv+CPL*ml)*temp+LOFF*mv
    q=phase_adjust(md,mv,ml,H,p0);er=abs(q['H_error'])/H
    ck(f'condensation_{p0}_{temp}_{rh}',abs(q['water_error'])<1e-10 and er<1e-12 and (q['saturation_ratio']<=1+1e-8) and q['ml']>=0 and q['mv']>=0 and ((q['ml']>1e-9)==(rh>1)))
    rows.append({'category':'phase','p_Pa':p0,'T_before_K':temp,'RH_initial':rh,'vapor_before':mv,'liquid_before':ml,**q,'energy_relative':er})
 # evaporating liquid at unsaturated initial condition, equilibrium is not forced if no liquid remains.
 for liquid in [1.,20.]:
    temp=285.;md=1000.;mv=.25*float(saturation_mass(md,temp,p0));ml=liquid
    H=(CPD*md+CPV*mv+CPL*ml)*temp+LOFF*mv
    q=phase_adjust(md,mv,ml,H,p0);er=abs(q['H_error'])/H
    ck(f'evaporation_{p0}_{liquid}',abs(q['water_error'])<1e-10 and er<1e-12 and q['ml']<ml and q['T']<temp and (q['ml']<1e-9 or abs(q['saturation_ratio']-1)<1e-8))
    rows.append({'category':'phase_evaporation','p_Pa':p0,'T_before_K':temp,'vapor_before':mv,'liquid_before':ml,**q,'energy_relative':er})
# Invalid input controls, no negative water or out-of-domain silently clipped.
for tag,func in [('negative_mass',lambda:interfaces([1,-1])),('negative_vapor',lambda:diagnose([1],[-.1],[0],[300000.])),('out_of_range_H',lambda:phase_adjust(1000.,0.,0.,1e8,90000.))]:
 try:func();ck(tag,False)
 except ValueError:ck(tag,True)
out={'rows':rows,'checks':checks,'passed':sum(checks.values()),'failed':[k for k,v in checks.items() if not v]}
open('hydrostatic-results.json','w').write(json.dumps(out,indent=2)+'\n')
print('rows',len(rows),'checks',out['passed'],'failed',out['failed'])
for cat in ['R07_matched','analytic_hydrostatic','moist_hydrostatic','phase','phase_evaporation']:
 a=[r for r in rows if r['category']==cat];print(cat,len(a),max(abs(r.get('energy_relative',0)) for r in a))
if out['failed']:raise SystemExit(1)
