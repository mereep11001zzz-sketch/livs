#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,subprocess,sys,shutil
R=Path(__file__).parent;C=Path(sys.argv[1]).resolve();O=Path(sys.argv[2]).resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
lock=json.load(open(R/'NATIVE-INPUT-LOCK.json'));spec=json.load(open(R/'NATIVE-PROFILES.json'))
for x in lock['files']:assert sha(C/x['path'])==x['sha256'],x['path']
files=('state.txt','state.txt.sha256','physical.bin','sync.bin','grasp.bin','safety.bin','contact.bin','fixture.txt','trace.jsonl','render-ledger.tsv','render-first.ppm','render-last.ppm','render-stats.json','task-stats.json')
checks=[]
for x in spec:
 n=x['name'];out=O/n;ref=C/'evidence'/n
 with (O/(n+'.log')).open('w') as f:subprocess.run([str(O/'native'),'--r26',str(C/'input'/x['fixture']),str(C/'input'/x['commands']),'-',str(out),*map(str,x['args'])],check=True,stdout=f,stderr=subprocess.STDOUT)
 for p in files+tuple(q.name for q in sorted(ref.glob('plan-*.json'))):
  h=sha(ref/p);assert h==sha(out/p),(n,p);checks.append({'profile':n,'file':p,'sha256':h})
 (O/'timings').mkdir(exist_ok=True);shutil.copy2(out/'timing.csv',O/'timings'/(n+'.csv'));shutil.rmtree(out); print(n,'exact',flush=True)
(O/'REPLAY-VERIFICATION.json').write_text(json.dumps({'binary_sha256':sha(O/'native'),'input_hashes':len(lock['files']),'comparisons':checks,'timings_excluded':True},indent=2)+'\n')
