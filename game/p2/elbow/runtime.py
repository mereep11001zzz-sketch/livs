"""Blender CLI. Check each retained Win64 frame using the full final skin."""
import sys,csv,json,hashlib
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'measure'))
from metrics import intersections
sys.path.insert(0,str(Path(__file__).parent))
from sections import topology,metrics
ev=root/'evidence/elbow23'
data=np.load(ev/'world.npz')
def inside_block(v,t):
 # Test every triangle against the interior, including the region outside the digit mask.
 half=np.array([16.,18.,42.5])-.05
 a=v[t]
 candidates=a[((a.min(1)<half)&(a.max(1)>-half)).all(1)]
 count=0
 for tri in candidates:
  poly=list(tri)
  for axis in range(3):
   for sign in (1,-1):
    new=[]
    for i,x in enumerate(poly):
     prev=poly[i-1]
     d1=x[axis]*sign-half[axis]
     d0=prev[axis]*sign-half[axis]
     if (d0<0)!=(d1<0):new.append(prev+(x-prev)*d0/(d0-d1))
     if d1<0:new.append(x)
    poly=new
  count+=int(bool(poly))
 return count
with Path(sys.argv[-1]).open('w',newline='') as f:
 out=csv.writer(f)
 out.writerow('frame name model lod pairs first_xyz inside floor_mm area perimeter broken fold95 fold_max middle ring little'.split())
 for r in map(json.loads,(ev/'wrist-run.jsonl').read_bytes().splitlines()):
  if 'markers' not in r:continue
  m=r['models'][r['config']['selected']]
  h=m['world_sha']
  v=data[h]
  assert hashlib.sha256(v.tobytes()).hexdigest()==h
  v=v.astype(float)*1000.
  t=data[m['sex']+str(m['lod'])+'tri']
  sex=m['sex']
  name=sex+str(m['lod'])
  meta={'bones':json.loads(str(data[sex+'meta']))}
  topo=topology(meta,(data[name+'rest'],t,None,data[name+'ids'],None))
  p=r['arm']['joints']
  marks=np.array([p['ArmL'],p['ForeL'],p['HandL'],r['piece']])*1000
  out.writerow([r['n'],r['stage'],m['sex'],m['lod'],*intersections(v,t),inside_block(v-np.array(r['piece'])*1000,t),round(v[:,1].min(),6),*metrics(v,topo,marks)])
