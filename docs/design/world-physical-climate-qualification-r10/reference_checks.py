"""Independent moment quadrature and exact warm-rain R09 branch regression."""
import json,numpy as np
from scipy.integrate import quad
from mixed_column import terminal
from rain_column import simulate
rows=[]
for j,a,b,rhop in [(2,841.9,.8,1000.),(4,11.72,.41,100.)]:
 for T in [250.,265.,280.]:
  for rho in [.65,1.0,1.2]:
   for q in [1e-6,.0001,.002]:
    md=np.array([rho]);w=np.zeros((5,1));w[j]=q*md;n0=8e6 if j==2 else 2e6*np.clip(np.exp(.12*(273.15-T)),1,1e11/2e6)
    lam=(np.pi*rhop*n0/(rho*q))**.25
    # independent numerical integration of exp size distribution weighted by mass;
    # transformed nondimensional diameter x=lambda*D, no gamma evaluation here
    ref=a*lam**(-b)*np.sqrt(1.225/rho)*quad(lambda x:x**(3+b)*np.exp(-x),0,np.inf)[0]/quad(lambda x:x**3*np.exp(-x),0,np.inf)[0]
    actual=terminal(md,w,np.array([T]),1,j,'moment')[0];rows.append(dict(species=j,T=T,rho=rho,q=q,actual=float(actual),quad=float(ref),error=float(abs(actual-ref))))
original=json.load(open('r09-warm-reference.json'))['rows'];reg=[]
for rc in original:
 if rc['n']!=80 or rc['sed_scheme']!='TVD':continue
 actual,h,p=simulate(80,rc['case'],2.5,sed_scheme='TVD')
 keys=['ground_rain_kgm2','final_vapor_kgm2','final_cloud_kgm2','final_rain_kgm2','water_relmax','energy_relmax']
 reg.append(dict(case=rc['case'],reference={k:rc[k] for k in keys},actual={k:actual[k] for k in keys},exact=all(actual[k]==rc[k] for k in keys)))
out=dict(moment=rows,regression=reg,quad_max=max(x['error'] for x in rows),r09_all_exact=all(x['exact'] for x in reg))
json.dump(out,open('reference-checks.json','w'),indent=2);print('moments',len(rows),'max error',out['quad_max'],'R09 warm',len(reg),out['r09_all_exact'])
