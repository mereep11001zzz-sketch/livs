"""Hydrostatic dry parcel diagnostic at R06 pressures: no radiation/condensation.
Analytic p,T,z profiles are independent of R06 fixed-height approximation."""
import sys,pathlib,json,numpy as np
from r06_atmosphere import PRESSURES,HEIGHTS,CP,RD,G,vertical
ps=10200*G;m=np.array([4000.,4000.,2200.]);k0=RD/CP
rows=[]
for ts in [260.,288.,305.]:
 for slope in [0.,.8,1.,1.2]:
    k=k0*slope
    t=ts*(PRESSURES/ps)**k
    z=-RD*ts/G*np.log(PRESSURES/ps) if k==0 else RD*ts/(G*k)*(1-(PRESSURES/ps)**k)
    h=CP*t+G*z;hf=CP*t+G*HEIGHTS
    aa=CP*m*(t-273.15);q=np.zeros(3)
    ap,qp,ex=vertical(aa,q,m,600.)
    rows.append({'surface_temp_K':ts,'relative_exponent':slope,'analytic_mse_Jkg':h.tolist(),'r06_fixed_height_mse_Jkg':hf.tolist(),'analytic_adjacent_difference_Jkg':(h[:-1]-h[1:]).tolist(),'r06_adjacent_difference_Jkg':(hf[:-1]-hf[1:]).tolist(),'r06_exchange_mass_kg_m2':ex,'r06_delta_T_K':((ap-aa)/(CP*m)).tolist(),'r06_total_sensible_error_J_m2':float(np.sum(ap-aa))})
open('vertical-results.json','w').write(json.dumps(rows,indent=2)+'\n')
for r in rows:print(r['surface_temp_K'],r['relative_exponent'],r['analytic_adjacent_difference_Jkg'],r['r06_adjacent_difference_Jkg'],r['r06_exchange_mass_kg_m2'])
