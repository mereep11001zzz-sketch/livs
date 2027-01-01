import json,numpy as np
from pathlib import Path
import base_r04 as base,dynamics_energy as energy,dynamics_pv as pv
from run import geometry
# Predeclared independent horizon: 10x original .2; R04 gates used unchanged.
o={'scope':'long-horizon stress at nondimensional rotation time 2; exact analytic reference; not adoption','end_nondim':2.,'runs':[],'global_qualified':False,'f06_qualified_rows_produced':0}
for mod in (base,energy,pv):
 mod.cfg['end_nondim']=2.
 for lev in (3,4):
  for case in ('moving','steady'):
   try:
    d=mod.run(geometry(lev,1250000),case);d.update(method=mod.__name__,level=lev,completed=True); print(mod.__name__,lev,case,d['pv_relative'],d['energy_relative'],flush=True)
   except (AssertionError, ValueError, FloatingPointError) as e:
    d=dict(method=mod.__name__,level=lev,case=case,completed=False,error=str(e))
   o['runs'].append(d)
Path('LONG-TIME-RESULTS.json').write_text(json.dumps(o,indent=2)+'\n')
