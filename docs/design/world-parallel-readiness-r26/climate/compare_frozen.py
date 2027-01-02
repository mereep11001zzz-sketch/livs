"""Matched previous immutable R25P physical outputs, compare without rewriting."""
import json,hashlib
from pathlib import Path
P=Path(__file__).parent;old=P.parent.parent/'parallel-r25/climate'
rows=[]
for n in ['wave_B','wave_C']:
 for l in [2,3,4,5]:
  a=old/f'NUM-{n}-{l}-1250000-R25P-1-normal.json';b=P/f'NUM-{n}-{l}-1250000-R26P-1-normal.json'
  if not a.exists() or not b.exists():continue
  x=json.load(open(a));y=json.load(open(b));r={'case':n,'level':l,'old_sha256':hashlib.sha256(a.read_bytes()).hexdigest(),'new_sha256':hashlib.sha256(b.read_bytes()).hexdigest()}
  for k in ['height_relative','velocity_relative','pv_relative','mass_relative','energy_dynamic_relative','potential_enstrophy_relative']:
   r[k]=dict(old=x[k],new=y[k],absolute_change=y[k]-x[k])
  r['new_solver']=y['pressure_geometry'];rows.append(r)
(P/'MATCHED-R25.json').write_text(json.dumps(dict(rows=rows,scope='same physical candidate on frozen prior geometry solver vs refined geometry; C L5 no prior integrated run'),indent=2)+'\n')
