#!/usr/bin/env python3
"""Independent native R13 fixed/short/continuous profile replay."""
import argparse,json,hashlib,subprocess
from pathlib import Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('contract',type=Path);p.add_argument('out',type=Path);a=p.parse_args();C=a.contract.resolve();O=a.out.resolve()
R=Path(__file__).parent
spec=json.loads((R/'NATIVE-PROFILES.json').read_text());lock=json.loads((R/'NATIVE-INPUT-LOCK.json').read_text())
for x in lock['files']:assert sha(C/x['path'])==x['sha256'],x['path']
results=[]
for q in spec:
 n=q['name'];layout=q['layout'];ref=C/'evidence'/n;dest=O/n
 cmd=[O/'native','--r13',C/'w142-r13/FX01-original.glb',C/'input'/(layout+'.glb'),C/'input'/(layout+'-fixture.tsv'),C/'input'/q['commands'],'-',dest,*map(str,q['args'])]
 with (O/(n+'.log')).open('w') as f:subprocess.run(list(map(str,cmd)),check=True,stdout=f,stderr=subprocess.STDOUT)
 for path in ('trace.jsonl','render-ledger.tsv','render-stats.json','render-first.ppm','render-last.ppm','state.txt','state.txt.sha256','physics10.bin','physics12.bin','route.bin','route-stats.json','registry.tsv','geometry.json'):
  if not (ref/path).is_file():continue
  h=sha(ref/path);assert h==sha(dest/path),(n,path);results.append({'profile':n,'file':path,'sha256':h,'pass':True})
 print(n,'exact',flush=True)
(O/'REPLAY-VERIFICATION.json').write_text(json.dumps({'binary_sha256':sha(O/'native'),'input_hashes':len(lock['files']),'comparisons':results,'timing_excluded':True},indent=2)+'\n')
