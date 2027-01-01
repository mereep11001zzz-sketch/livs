import json,numpy as np
from pathlib import Path
from scipy.interpolate import BarycentricInterpolator
P=Path(__file__).parent;R=json.load(open(P/'REFERENCE-RESULTS.json'));x=np.linspace(-1,1,401);out=[]
for name in sorted({r['name'] for r in R}):
 a=[r for r in R if r['name']==name];v=[BarycentricInterpolator(r['x'],[r['h'],r['U'],r['V']],axis=1,rng=0)(x) for r in a];z=v[-1]
 for r,vv in zip(a,v):
  out.append(dict(case=name,N=r['N'],rtol=r['rtol'],max_absolute_difference_h_m_U_m_s_V_m_s=np.max(abs(vv-z),axis=1).tolist(),mass_relative=r['mass_relative'],energy_relative=r['energy_relative'],pv_enstrophy_relative=r['pv_enstrophy_relative'],max_change_h_m=r['max_change_h'],min_depth_m=r['min_depth']))
(P/'REFERENCE-COMPARISON.json').write_text(json.dumps(out,indent=2)+'\n')
