import json,time,sys
from pathlib import Path
from run import geometry
import base_r04 as b
from moment import Moment
P=Path(__file__).parent;b.cfg['end_nondim']=2.;b.Model=Moment;level=int(sys.argv[1]);R=int(sys.argv[2]);runs=[];cost=[]
class Capture(Moment):
 diag_shared=None
 def __init__(self,m,om):
  super().__init__(m,om);Capture.diag_shared=self.diag
b.Model=Capture
for case in ['moving','steady']:
 t=time.perf_counter();m=geometry(level,R);start=time.perf_counter();geo=start-t
 try:r=b.run(m,case);r['completed']=True
 except (AssertionError,ValueError,FloatingPointError) as e:r=dict(case=case,completed=False,error=str(e))
 r.update(candidate='moment_geometry',level=level,radius_m=R,cells=len(m['A']),horizon=2.,diagnostic=Capture.diag_shared);runs.append(r);cost.append(dict(candidate='moment_geometry',case=case,geometry_wall_s=geo,model_and_steps_wall_s=time.perf_counter()-start));print(case,r.get('height_relative'),r.get('pv_relative'),r.get('energy_dynamic_relative'),Capture.diag_shared,flush=True)
 (P/f'MOMENT-{level}-{R}.json').write_text(json.dumps(runs,indent=2)+'\n');(P/f'MOMENT-COST-{level}-{R}.json').write_text(json.dumps(cost,indent=2)+'\n')
