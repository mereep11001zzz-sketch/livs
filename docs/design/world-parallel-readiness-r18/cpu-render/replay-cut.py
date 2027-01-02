#!/usr/bin/env python3
"""Independent native cut/reopen controls at closure and actual target transitions."""
from pathlib import Path
import sys,subprocess,json,hashlib
C=Path(sys.argv[1]).resolve();O=Path(sys.argv[2]).resolve();native=O/'native';A=C/'evidence/r18-audit';base=O/'A-main'
assert native.exists();out=O/'cuts';out.mkdir(exist_ok=True)
files=('state.txt','state.txt.sha256','physics10.bin','physics12.bin','route.bin','task-stats.json','registry.tsv','geometry.json','trace.jsonl','render-ledger.tsv','render-stats.json','render-first.ppm','render-last.ppm')
checks=[]
for x in json.loads((Path(__file__).parent/'CUT-INPUT-LOCK.json').read_text())['files']:
 assert hashlib.sha256((C/x['path']).read_bytes()).hexdigest()==x['sha256'],x['path']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for tick in (350,499,1008):
 for phase in ('first','resume'):
  name=f'cut{tick}-{phase}';ref=A/name;cmd=A/(name+'.cmd');dest=out/name;state='-' if phase=='first' else str(out/f'cut{tick}-first/state.txt')
  with (out/(name+'.log')).open('w') as f:subprocess.run([str(native),'--r18',str(C/'w142-r18/FX01-original.glb'),str(C/'input/A-alt78.glb'),str(C/'input/A-alt78-fixture.tsv'),str(cmd),state,str(dest),'1','0','1','0','1','0','2'],stdout=f,stderr=subprocess.STDOUT,check=True)
  # authoritative cut outputs and endpoint image exact; render-stats depend on requested cadence.
  for p in files:
   if p=='render-stats.json':continue
   h=sha(ref/p);assert h==sha(dest/p),(name,p);checks.append({'cut':name,'file':p,'sha256':h})
 first=out/f'cut{tick}-first';resume=out/f'cut{tick}-resume'
 assert sha(first/'render-last.ppm')==sha(resume/'render-first.ppm')
 assert sha(resume/'render-last.ppm')==sha(base/'render-last.ppm')
 checks.append({'cut':tick,'file':'boundary/last PPM','pass':True})
 assert (first/'trace.jsonl').read_bytes()+(resume/'trace.jsonl').read_bytes()==(base/'trace.jsonl').read_bytes()
 assert (first/'render-ledger.tsv').read_text().splitlines()+(resume/'render-ledger.tsv').read_text().splitlines()[2:]==(base/'render-ledger.tsv').read_text().splitlines()
 checks.append({'cut':tick,'file':'joined trace/ledger','pass':True})
(out/'CUT-VERIFICATION.json').write_text(json.dumps({'checks':len(checks),'records':checks},indent=2)+'\n')
