#!/usr/bin/env python3
"""Independent native resume after claims, pending consultation, or handoff."""
from pathlib import Path
import sys,subprocess,json,hashlib
C=Path(sys.argv[1]).resolve();O=Path(sys.argv[2]).resolve();E=C/'evidence';out=O/'cuts';out.mkdir(exist_ok=True);checks=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for x in json.loads((Path(__file__).parent/'CUT-INPUT-LOCK.json').read_text())['files']:assert sha(C/x['path'])==x['sha256'],x['path']

for label,target,scenario in [('handoff-pre-drive','A-handoff20',0),('coop-consent','A-coop20',2),('coop-pre-drive','A-coop20',2),('coop-contribution','A-coop20',2)]:
 first=None
 for phase,source in [('split','prefix'),('join','suffix')]:
  name=f'r20-{phase}-{label}';d=out/name;cmd=C/'input'/f'r20-{source}-{label}.txt';state='-' if phase=='split' else str(first/'state.txt')
  with (out/(name+'.log')).open('w') as log:subprocess.run([str(O/'native'),'--r20',str(C/'w142-r20/FX01-original.glb'),str(C/'input/A-alt78.glb'),str(C/'input/A-alt78-fixture.tsv'),str(cmd),state,str(d),'0','0','1','0','1',str(scenario),'2'],stdout=log,stderr=subprocess.STDOUT,check=True)
  for f in ('state.txt','state.txt.sha256','physics19.bin','physics10.bin','slot.bin','coop.bin','render-first.ppm','render-last.ppm','render-stats.json','task-stats.json','trace.jsonl','render-ledger.tsv'):
   h=sha(E/name/f);assert h==sha(d/f),(name,f);checks.append({'case':name,'file':f,'sha256':h})
  if phase=='split':first=d
  else:
   assert sha(first/'render-last.ppm')==sha(d/'render-first.ppm') and sha(d/'render-last.ppm')==sha(E/target/'render-last.ppm')
   assert (first/'trace.jsonl').read_bytes()+(d/'trace.jsonl').read_bytes()==(E/target/'trace.jsonl').read_bytes()
   assert (first/'render-ledger.tsv').read_text().splitlines()+(d/'render-ledger.tsv').read_text().splitlines()[2:]==(E/target/'render-ledger.tsv').read_text().splitlines()
   checks.append({'case':label,'file':'boundary+final PPM + trace/ledger','exact':True})
(out/'CUT-VERIFICATION.json').write_text(json.dumps({'checks':len(checks),'records':checks},indent=2)+'\n')
