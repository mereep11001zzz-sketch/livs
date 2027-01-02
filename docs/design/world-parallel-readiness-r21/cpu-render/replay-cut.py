#!/usr/bin/env python3
from pathlib import Path
import sys,hashlib,json,subprocess
C=Path(sys.argv[1]).resolve();O=Path(sys.argv[2]).resolve();E=C/'evidence';out=O/'cuts';out.mkdir(exist_ok=True)
cases=[('pending-consent','normal'),('physical-support','normal'),('one-contribution','normal'),('withdrawal','withdraw-left'),('reposition','early-reposition'),('late-recovery-mid','late-recovery')]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
lock=Path(__file__).parent/'results/CUT-INPUT-LOCK.json'
if lock.is_file():
 for x in json.load(open(lock))['files']:assert sha(C/x['path'])==x['sha256'],x['path']
checks=[];P=[]
files=['state.txt','state.txt.sha256','support.bin','sync.bin','trace.jsonl','render-ledger.tsv','render-first.ppm','render-last.ppm','render-stats.json','task-stats.json']
for label,case in cases:
 first=None
 for phase,kind in [('split','prefix'),('join','suffix')]:
  name=f'r21-{phase}-{label}';d=out/name;cmd=C/'input'/f'r21-{kind}-{label}.txt';state='-' if phase=='split' else str(first/'state.txt');P.append(cmd)
  with (out/(name+'.log')).open('w') as log:subprocess.run([str(O/'native'),'--r21',str(cmd),state,str(d),'0','0','1'],check=True,stdout=log,stderr=subprocess.STDOUT)
  for f in files:
   p=E/name/f;P.append(p);h=sha(p);assert h==sha(d/f),(name,f);checks.append({'case':name,'file':f,'sha256':h})
  if phase=='split':first=d
  else:
   ref=E/f'support-{case}21';assert sha(first/'render-last.ppm')==sha(d/'render-first.ppm') and sha(d/'render-last.ppm')==sha(ref/'render-last.ppm')
   assert (first/'trace.jsonl').read_bytes()+(d/'trace.jsonl').read_bytes()==(ref/'trace.jsonl').read_bytes()
   assert (first/'render-ledger.tsv').read_text().splitlines()+(d/'render-ledger.tsv').read_text().splitlines()[2:]==(ref/'render-ledger.tsv').read_text().splitlines()
   checks.append({'case':label,'file':'boundary+last PPM and joined trace/ledger','exact':True})
(out/'CUT-VERIFICATION.json').write_text(json.dumps({'checks':len(checks),'records':checks},indent=2)+'\n')
(out/'CUT-INPUT-LOCK.json').write_text(json.dumps({'root':'parallel-r21/contract','files':[{'path':str(p.relative_to(C)),'bytes':p.stat().st_size,'sha256':sha(p)}for p in sorted(set(P))]},indent=2)+'\n')
