"""Reconstruct the mesh positions captured in the Win64 renderer at each named stage."""
from pathlib import Path
import numpy as np,json,hashlib
def read(p):return json.loads(p.read_bytes())
ev=Path(__file__).resolve().parents[1]/'evidence/thorax19'
def samples():
 events=[json.loads(line) for line in (ev/'thorax-run.jsonl').read_bytes().splitlines()]
 frames=[r for r in events if r['event']=='frame']
 index=read(ev/'body-stills.json')
 return {k:frames[n] for k,n in index.items()}
def restore(data,m):
 for layer,sha in zip([m['lod'],2,3,4],m['parts']):
  key=m['sex']+str(layer)
  v=data[key].copy()
  v[data[sha+'-ids']]=data[sha]
  assert hashlib.sha256(v.tobytes()).hexdigest()==sha
  yield v.astype(float)*1000,data[key+'tri']
