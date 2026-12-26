from physical_column import *
import json,numpy as np
from pathlib import Path
p=Path(__file__).parent; results=[]
for Tc,z in [(30,0),(15,0),(-30,0),(10,1500),(0,2500),(-30,8000)]:
 a=build_column(Tc,1,z); T=Tc+273.15; ps=float(a['surface_pressure_Pa'])
 lower=a['p_interfaces_Pa'][:-1];upper=a['p_interfaces_Pa'][1:]
 # Split exactly at freezing isotherm, then 64pt Gaussian quadrature each phase.
 pn_freeze=ps*(273.15/T)**(1/K); x,w=np.polynomial.legendre.leggauss(64);ref=np.zeros(2)
 for i,(a0,b0) in enumerate(zip(upper,lower)):
  piv=np.clip(pn_freeze,a0,b0)
  for l,h in [(a0,piv),(piv,b0)]:
   if h<=l:continue
   pn=(h+l)/2+x*(h-l)/2
   ref[i]+=np.dot(w,qsat(T*(pn/ps)**K,pn))*(h-l)/2/G
 err=(a['capacity_mm']-ref)/ref
 results.append({'T_C':Tc,'height_m':z,'five_point_mm':a['capacity_mm'].tolist(),'split64_mm':ref.tolist(),'relative_error':err.tolist()})
out={'cases':results,'max_abs_relative_error':float(max(np.max(np.abs(r['relative_error'])) for r in results)),'scope':'independent six synthetic quadrature comparisons to phase-split 64-point reference; no source change'}
(p/'quadrature-review.json').write_text(json.dumps(out,indent=2)); print(out)
