"""Thermodynamic ice equilibrium (not mixed-phase cloud microphysics).
Consistent vapor/ice/liquid enthalpies and water, pure equilibrium only."""
import numpy as np,json,sys
from scipy.optimize import brentq
from r08_hydrostatic import CPD,CPV,CPL,RD,RV,LOFF,TR,saturation_pressure
EPS=RD/RV;CPI=2106.;LF=333700.;IOFF=(CPL-CPI)*TR-LF
def ice_es(T):
 Lc=LOFF-IOFF;dc=CPV-CPI
 return 611.21*np.exp(Lc/RV*(1/TR-1/T)+dc/RV*np.log(T/TR))
def sat(T,p,phase):
 e=(ice_es(T) if phase=='ice' else saturation_pressure(T));return EPS*e/(p-e)
def ent(T,v,l,i):return (CPD+CPV*v+CPL*l+CPI*i)*T+LOFF*v+IOFF*i
def state(T,p,rt,phase):
 v=min(rt,float(sat(T,p,phase)));return v,rt-v if phase=='liquid' else 0.,rt-v if phase=='ice' else 0.
def equilibrate(p,rt,H):
 vi,li,ii=state(TR,p,rt,'ice');vl,ll,il=state(TR,p,rt,'liquid')
 h_i=ent(TR,vi,li,ii);h_l=ent(TR,vl,ll,il)
 if h_i<=H<=h_l and ii>0:
  frac=(H-h_i)/(h_l-h_i);v=vi;l=ii*frac;i=ii-l;T=TR;phase='mixed'
 else:
  phase='ice' if H<h_i else 'liquid';bounds=(180.,TR) if phase=='ice' else (TR,340.)
  T=brentq(lambda t:ent(t,*state(t,p,rt,phase))-H,*bounds,xtol=1e-10);v,l,i=state(T,p,rt,phase)
 return {'T':T,'vapor':v,'liquid':l,'ice':i,'phase':phase,'water_error':(v+l+i)-rt,'energy_relative':abs(ent(T,v,l,i)-H)/max(abs(H),1)}
sys.path.insert(0,'reference');from romps_lcl import lcl as ref
rows=[];ldl=[]
for p in [50000.,70000.,90000.]:
 for temp in [240.,260.,268.,280.,295.]:
  ph='ice' if temp<TR else 'liquid'
  for ratio in [.7,1.3]:
   r=ratio*float(sat(temp,p,ph));H=ent(temp,r,0.,0.);s=equilibrate(p,r,H);rows.append({'input_p':p,'input_T':temp,'input_r':r,'ratio':ratio,**s})
 for frac in [0.,.25,.5,.75,1.]:
  rt=float(sat(TR,p,'liquid'))+.003;v=rt-.003;l=.003*frac;i=.003-l;H=ent(TR,v,l,i);s=equilibrate(p,rt,H)
  rows.append({'input_p':p,'input_T':TR,'melt_fraction':frac,'expect_liquid':l,**s})
# Independent author LDL, same constants exact root vs closed Lambert W.
for p in [70000.,90000.]:
 for T in [245.,260.,270.]:
  for rh in [.4,.7,.95]:
   tt=273.16;pt=611.65;e0=2.374e6;esub=.3337e6;rd=287.04;rv=461.;cpa=719+rd;cpv=1418+rv;cvs=1861.
   def eice(t):return pt*(t/tt)**((cpv-cvs)/rv)*np.exp((e0+esub-(1418-cvs)*tt)/rv*(1/tt-1/t))
   ee=rh*eice(T);r=(rd/rv)*ee/(p-ee);k=(rd+rv*r)/(cpa+cpv*r)
   pp=brentq(lambda pp:pp*r/(rd/rv+r)-eice(T*(pp/p)**k),p*.01,p,xtol=1e-8)
   z=(cpa+cpv*r)/(1+r)/9.81*(T-T*(pp/p)**k);zref=float(ref(p,T,rhs=rh,return_ldl=True))
   ldl.append({'p':p,'T':T,'RH_ice':rh,'root_m':z,'Romps_m':zref,'abs_error':abs(z-zref)})
out={'phase_cases':rows,'LDL_cases':ldl,'phase_checks':all(abs(z['water_error'])<1e-12 and z['energy_relative']<1e-12 and ('melt_fraction' not in z or abs(z['liquid']-z['expect_liquid'])<1e-9) for z in rows),'ldl_checks':all(z['abs_error']<1e-6 for z in ldl),'scope':'Equilibrium thermodynamics only; ice precipitation and nucleation not implemented.'}
open('ice-results.json','w').write(json.dumps(out,indent=2)+'\n')
print('phase',len(rows),out['phase_checks'],'max energy err',max(z['energy_relative'] for z in rows),'LDL',len(ldl),out['ldl_checks'],'max LDL err', max(z['abs_error'] for z in ldl))
