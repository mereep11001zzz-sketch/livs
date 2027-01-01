"""Matched R06 local pressure-adjoint high resolution, tested both radii and solutions."""
import json
from pathlib import Path
from local_adjoint import Adj
from run import geometry
import base_r04 as b
P=Path(__file__).parent
b.Model=Adj;Adj.fraction=.5;b.cfg['end_nondim']=2.
runs=[]
for R in b.cfg['radius_m']:
 for case in ('moving','steady'):
  try:
   r=b.run(geometry(5,R),case);r.update(radius_m=R,level=5,horizon=2,completed=True)
   print(R,case,r['height_relative'],r['velocity_relative'],r['pv_relative'],r['energy_dynamic_relative'],flush=True)
  except (AssertionError,ValueError,FloatingPointError) as e:r=dict(radius_m=R,level=5,case=case,completed=False,error=str(e))
  runs.append(r)
  (P/'HIGH-RESULTS.json').write_text(json.dumps({'scope':'R06 local adjoint f=.5, fixed horizon and threshold, no adoption','runs':runs},indent=2)+'\n')
