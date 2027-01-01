"""Long moving case resolution/time-step independence, fixed local adjoint fraction=0.5."""
import json
from pathlib import Path
from local_adjoint import Adj
import base_r04 as b
from run import geometry
P=Path(__file__).parent
b.Model=Adj;Adj.fraction=.5;b.cfg['end_nondim']=2.0
runs=[]
for lev,mult in [(4,2),(5,1)]:
 try:
  r=b.run(geometry(lev,1250000),'moving',nmult=mult);r.update(level=lev,nmult=mult,completed=True);print(lev,mult,r['height_relative'],r['pv_relative'],flush=True)
 except (AssertionError,ValueError,FloatingPointError) as e:r=dict(level=lev,nmult=mult,completed=False,error=str(e))
 runs.append(r)
(P/'LOCAL-TIME-RESULTS.json').write_text(json.dumps({'scope':'independent time/space diagnostic, unchanged 2562-cell gate, no adoption','runs':runs},indent=2)+'\n')
