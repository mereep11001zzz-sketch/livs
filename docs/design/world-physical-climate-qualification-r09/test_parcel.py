import json,sys,numpy as np
from scipy.optimize import brentq
from parcel import *
sys.path.insert(0,'reference')
from romps_lcl import lcl as ref_lcl
# Independent root with author's published constants, same constitutive formula.
def matched_romps(p,T,rh):
 tt=273.16;pt=611.65;e0=2.3740e6;rd=287.04;rv=461.;cpa=719+rd;cpv=1418+rv;cpl=4119.
 def es(t):return pt*(t/tt)**((cpv-cpl)/rv)*np.exp((e0-(1418-cpl)*tt)/rv*(1/tt-1/t))
 e=rh*es(T);r=(rd/rv)*e/(p-e);cpm=(cpa+cpv*r)/(1+r);kap=(rd+rv*r)/(cpa+cpv*r)
 if rh==1:return 0.
 pp=brentq(lambda pp:pp*r/(rd/rv+r)-es(T*(pp/p)**kap),p*.01,p,xtol=1e-9)
 return cpm*(T-T*(pp/p)**kap)/9.81
rows=[];checks={}
for p in [70000.,90000.,101500.]:
 for t in [280.,290.,305.]:
  for rh in [.3,.5,.75,.95,1.]:
    ref=float(ref_lcl(p,t,rhl=rh));match=matched_romps(p,t,rh);r=float(r_from_RH(t,p,rh));own=lcl(p,t,r)[2]
    er=abs(match-ref);eo=abs(own-ref)
    checks[f'LCL_{p}_{t}_{rh}']=er<1e-6 and eo<=20.
    rows.append({'category':'LCL','p':p,'T':t,'RH':rh,'Romps_m':ref,'same_constants_m':match,'R08_constants_m':own,'matched_err_m':er,'R08_err_m':eo})
# R08 exact inlet, controls and grid/step test with varied inlet states.
for t in [285.,290.,305.]:
 for p0 in [90000.,101500.]:
  for rh in [.65,.85,.98]:
   r=float(r_from_RH(t,p0,rh))
   for p1 in [p0*.9,p0*.8]:
    for retain in [True,False]:
      a=path(p0,t,r,p1,retain,256);b=path(p0,t,r,p1,retain,512);step=abs(a['T']-b['T'])
      key=f'asc_{p0}_{t}_{rh}_{p1}_{retain}'
      checks[key]=step<1e-5 and abs(b['firstlaw_relative'])<1e-9 and abs(b['water_residual'])<1e-12 and b['entropy_error']<1e-7
      rows.append({'category':'ascent','p0':p0,'T0':t,'RH':rh,'retain':retain,'step_err_K':step,**b})
q=lcl(90000,290,.012);a=path(90000,290,.012,70000,True);b=path(90000,290,.012,70000,False)
env=density_T(279.35,.002);bu=G*(density_T(a['T'],a['rv'],a['rl'])/env-1);bf=G*(density_T(b['T'],b['rv'],0.)/env-1);bn=G*(density_T(a['T'],a['rv'],0.)/env-1)
checks['R08_loaded_control']=abs(q[0]-87530.4838337673)<1e-5 and bu<0 and bf>0 and bn>0 and abs(a['T']-278.8330705983251)<1e-7
out={'rows':rows,'loaded_control':{'LCL':q,'retain':a,'fallout':b,'B_retained':bu,'B_fallout':bf,'B_wrong_omit_loading':bn},'checks':{k:bool(v) for k,v in checks.items()},'passed':sum(bool(v) for v in checks.values()),'failed':[k for k,v in checks.items() if not v]}
open('parcel-results.json','w').write(json.dumps(out,indent=2)+'\n');print('cases',len(rows),'passed',out['passed'],'failed',out['failed']);print('LCL errors',max(a['matched_err_m'] for a in rows if a['category']=='LCL'),max(a['R08_err_m'] for a in rows if a['category']=='LCL'));print('loaded',out['loaded_control'])
