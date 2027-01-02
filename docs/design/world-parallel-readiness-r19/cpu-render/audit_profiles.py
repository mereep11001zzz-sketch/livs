#!/usr/bin/env python3
from pathlib import Path
import sys,json,hashlib
C=Path(sys.argv[1]);R=Path(__file__).parent;O=Path(sys.argv[2]);S=json.loads((R/'NATIVE-PROFILES.json').read_text());e=C/'evidence';checks=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base=e/'A-main19'
for spec in S:
 n=spec['name'];d=e/n;meta=json.loads((d/'render-stats.json').read_text());assert not any(meta[k] for k in ('color_diff','depth_diff','native_diff'))
 if spec['commands']!='A-main-r19.txt':continue
 files=['trace.jsonl','render-ledger.tsv','state.txt','state.txt.sha256','physics10.bin','physics19.bin','slot.bin','route-stats.json','task-stats.json','registry.tsv','geometry.json']
 if meta['camera']==0 and meta['detail']==1:files+=['render-first.ppm','render-last.ppm']
 for f in files:
  if not (base/f).exists():continue
  h=sha(base/f);assert h==sha(d/f),(n,f);checks.append({'profile':n,'file':f,'sha256':h})
 a=meta['cadence'];ticks=len((d/'render-ledger.tsv').read_text().splitlines())-2
 assert meta['frames']==(1+ticks*a if a else 1+bool(ticks))
 if n!='A-main19':
  g=list(sorted((base/'grids').glob('*.bin')));h=list(sorted((d/'grids').glob('*.bin')))
  assert [x.name for x in g]==[x.name for x in h]
  for x,y in zip(g,h):assert sha(x)==sha(y);checks.append({'profile':n,'file':'grids/'+x.name,'sha256':sha(x)})
O.write_text(json.dumps({'comparisons':len(checks),'records':checks},indent=2)+'\n')
