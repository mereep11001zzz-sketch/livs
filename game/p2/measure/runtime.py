"""Blender CLI. Recompute per-frame measurements from Win64 world vertices."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics import summary,intersections
import json,csv,numpy as np,hashlib
root=Path(__file__).resolve().parents[1]
ev=root/'evidence/measure21'
data=np.load(ev/'world.npz')
with Path(sys.argv[-1]).open('w',newline='') as f:
 out=csv.writer(f)
 out.writerow('frame name model lod pairs first_xyz height floor shin femur pelvis trunk thorax neck head upper fore shoulders hips wrist_c ankle_c open pelvis_x pelvis_z head_x head_z'.split())
 for suite in ['measure','reload']:
  for r in map(json.loads,(ev/(suite+'-run.jsonl')).read_bytes().splitlines()):
   if 'markers' not in r:continue
   for m in r['models']:
    if not m['visible']:continue
    name=r['stage'] if suite=='measure' else 'reload'
    sha=m['world_sha']
    v=data[sha]
    assert hashlib.sha256(v.tobytes()).hexdigest()==sha
    t=data[m['sex']+str(m['lod'])+'tri']
    center=np.array(m['pos'])*[1,0,1]
    v=(v-center)*1000
    p={k:np.array(a)-center for k,a in m['pivots'].items()}
    fields=[r['n'],name,m['sex'],m['lod'],*intersections(v,t)]
    if r['grip'] or name in ('stride','lift','low'):
     values=[v[:,1].max(),v[:,1].min()]+['']*18
    else:values=summary(v,t,p)
    # Portraits align eyes or wrists. Retain the absolute minimum separately.
    values[0]=round(float(np.ptp(v[:,1])),5)
    out.writerow(fields+values)
