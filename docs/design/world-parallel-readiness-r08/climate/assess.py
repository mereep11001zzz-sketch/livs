import json,time,sys
from pathlib import Path
from run import geometry
import base_r04 as b
from correction import CurlCorrected
P=Path(__file__).parent
b.Model=CurlCorrected;b.cfg['end_nondim']=2.
level=int(sys.argv[1]);radius=int(sys.argv[2]);runs=[];cost=[]
for name,mix in [('baseline_adj_f05',0.),('curl_LS_half',.5),('curl_LS_full',1.)]:
 CurlCorrected.curl_mix=mix
 for case in ['moving','steady']:
  t=time.perf_counter();m=geometry(level,radius);geom=time.perf_counter()-t;t=time.perf_counter()
  try:r=b.run(m,case);r['completed']=True
  except (AssertionError,FloatingPointError,ValueError) as e:r=dict(case=case,completed=False,error=str(e))
  cost.append(dict(candidate=name,case=case,geometry_wall_s=geom,model_and_steps_wall_s=time.perf_counter()-t));r.update(candidate=name,mix=mix,level=level,radius_m=radius,cells=len(m['A']),horizon=2.)
  runs.append(r);print(name,case,r.get('height_relative'),r.get('pv_relative'),r.get('energy_dynamic_relative'),flush=True)
  (P/f'NUM-{level}-{radius}.json').write_text(json.dumps(runs,indent=2)+'\n');(P/f'COST-{level}-{radius}.json').write_text(json.dumps(cost,indent=2)+'\n')
