#!/usr/bin/env python3
from pathlib import Path
import sys,json,hashlib
C=Path(sys.argv[1]);R=Path(__file__).parent;O=Path(sys.argv[2]);S=json.loads((R/'NATIVE-PROFILES.json').read_text());e=C/'evidence';checks=[];groups={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for q in S:groups.setdefault(q['commands'],[]).append(q['name'])
for command,names in groups.items():
 base=e/names[0]
 for n in names:
  d=e/n;meta=json.loads((d/'render-stats.json').read_text());assert not any(meta[k] for k in ('color_diff','depth_diff','native_diff'))
  files=['trace.jsonl','render-ledger.tsv','state.txt','state.txt.sha256','physics10.bin','physics19.bin','slot.bin','coop.bin','task-stats.json']
  if meta['camera']==0 and meta['detail']==1:files+=['render-first.ppm','render-last.ppm']
  if len(names)>1:
   for f in files:
    h=sha(base/f);assert h==sha(d/f),(n,f);checks.append({'profile':n,'file':f,'sha256':h})
  a=meta['cadence'];ticks=len((d/'render-ledger.tsv').read_text().splitlines())-2
  assert meta['frames']==(1+ticks*a if a else 1+bool(ticks))
O.write_text(json.dumps({'comparisons':len(checks),'records':checks,'groups':groups},indent=2)+'\n')
