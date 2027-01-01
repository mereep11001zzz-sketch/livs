"""Isolated melt/freeze and optical diameter coverage: no snow optical substitution."""
import numpy as np,json
from mixed_column import ent,temp,cp,TR,LF,G
from mixed_column import CPI, CPL,fixture,F
A=np.load('mixed-profiles.npz')
rows=[]
for md in [1.,10.]:
 for condensate in [.001,.01,.1]:
  for initT in [271.,273.15,275.]:
   for direction in ['freeze','melt']:
    v=.003*md;mass=condensate*md;w=np.array([[v],[mass if direction=='freeze' else 0.],[0.],[0.],[mass if direction=='melt' else 0.]])
    H=ent(np.array([md]),w,np.array([initT]));C0=cp(np.array([md]),w)[0]
    dC=(CPI-CPL) if direction=='freeze' else (CPL-CPI)
    # Energy balance referenced to TR: H1-H0 = C1*(T1-TR)-C0*(T0-TR) +/- LF*mass.
    amt=min(mass,abs(initT-TR)*C0/LF) if ((direction=='freeze' and initT<TR) or (direction=='melt' and initT>TR)) else 0.
    if direction=='freeze':w[1]-=amt;w[4]+=amt
    else:w[4]-=amt;w[1]+=amt
    C1=C0+dC*amt;expect=TR+(C0*(initT-TR)+(LF*amt if direction=='freeze' else -LF*amt))/C1
    actual=temp(np.array([md]),w,H)[0]
    rows.append(dict(direction=direction,md=md,condensate=condensate,initialT=initT,transfer_kg=amt,expected_T=expect,actual_T=float(actual),error=float(abs(actual-expect))))
# Geometric mass/area diameter 3/lambda from exponential spherical snow model;
# different definition from RRTMGP cloud ice optical diameter, so only flag sizes, no treatment as cloud ice.
snow=[]
for case in F['cases']:
 f=fixture(80,case);pr=A[f'{case}-80-2.5-prof'];rho=f['rho'];dz=f['dz']
 for j in [0,5,15,30]:
  q=pr[j,4];T=pr[j,5];n0=2e6*np.clip(np.exp(.12*(TR-T)),1,1e11/2e6);inv=(rho*q/(np.pi*100*n0))**.25;d=3*inv*1e6
  mass=q*rho*dz;mask=mass>1e-12;tot=mass.sum()
  snow.append(dict(case=case,time_s=j*60,snow_path=float(tot*1000),diam_min_um=float(d[mask].min()) if mask.any() else None,diam_max_um=float(d[mask].max()) if mask.any() else None,mass_fraction_over_180um=float(mass[d>180].sum()/tot) if tot>0 else None))
out=dict(latent=rows,max_error=max(x['error'] for x in rows),snow_diameter_screen=snow)
json.dump(out,open('phase-latent-results.json','w'),indent=2);print('phase cases',len(rows),'max error',out['max_error'],'snow snapshots',len(snow))
