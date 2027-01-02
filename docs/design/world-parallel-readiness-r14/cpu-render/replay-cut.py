#!/usr/bin/env python3
"""Run independent build through R14 actual restart at D's fallback checkpoint."""
import argparse,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('contract',type=Path);p.add_argument('native_binary',type=Path);p.add_argument('out',type=Path);a=p.parse_args();C=a.contract.resolve();B=a.native_binary.resolve();O=a.out.resolve();O.mkdir(exist_ok=True)
R=C/'evidence/r14-audit';E=C/'w142-r14';I=C/'input';names=('cut183','cut421','cut422');checks=[];pins=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n in names:
 for suffix in ('first','resume'):
  k=n+'-'+suffix;ref=R/k;dest=O/k;cmd=R/(k+'.cmd')
  if not (ref/'render-stats.json').is_file():continue
  state=O/(n+'-first')/'state.txt' if suffix=='resume' else '-'
  with (O/(k+'.log')).open('w') as f: subprocess.run(list(map(str,[B,'--r14',E/'FX01-original.glb',I/'A-alt78.glb',I/'A-alt78-fixture.tsv',cmd,state,dest,0,1,1,0,1])),check=True,stdout=f,stderr=subprocess.STDOUT)
  pins.append({'path':str(cmd.relative_to(C)),'sha256':sha(cmd)})
  for f in ('trace.jsonl','render-ledger.tsv','render-stats.json','render-first.ppm','render-last.ppm','state.txt','state.txt.sha256','physics10.bin','physics12.bin','route.bin','route-stats.json','task-stats.json','registry.tsv','geometry.json'):
   h=sha(ref/f);assert sha(dest/f)==h,(k,f);checks.append({'profile':k,'file':f,'sha256':h})
  print(k,'exact',flush=True)
 # renderer context is recreated on resume, boundary image must still match first's last
 if (O/(n+'-resume')/'render-first.ppm').is_file():
  f=O/(n+'-first')/'render-last.ppm';g=O/(n+'-resume')/'render-first.ppm';assert sha(f)==sha(g)
  checks.append({'profile':n,'file':'restart_boundary_render_ppm','sha256':sha(f)})
(O/'CUT-VERIFICATION.json').write_text(json.dumps({'binary_sha256':sha(B),'compared':checks,'commands':pins,'scope':'actual D cut command and independent preceding checkpoint, no validation profile duplication'},indent=2)+'\n')
