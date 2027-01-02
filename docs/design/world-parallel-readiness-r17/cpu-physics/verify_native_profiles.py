from pathlib import Path
from collections import defaultdict
import csv,json,hashlib,sys
p=Path(sys.argv[1]);prof=Path(sys.argv[2]);cases={l.split()[1]:int(l.split()[3]) for l in prof.read_text().splitlines() if l.startswith('CASE ')}
rows={};counts=defaultdict(int)
for r in csv.DictReader((p/'native-pose.csv').open()):
 key=(r['case'],int(r['tick']),int(r['body']));ph=r.pop('phase')
 if ph=='continuous':assert key not in rows;rows[key]=r
 else:assert r==rows[key],(key,ph);counts[(key[0],ph)]+=1
assert len(rows)==sum(2*(t+1) for t in cases.values()) and all(counts[n,'replay']==2*(t+1) for n,t in cases.items())
cuts=[(n,int(ph.split('-')[1]),z) for (n,ph),z in counts.items() if ph.startswith('restore-')]
assert all(z==2*(cases[n]-t) for n,t,z in cuts)
r=dict(continuous_rows=len(rows),replay_rows=len(rows),restore_cuts=len(cuts),restore_rows=sum(z for n,t,z in cuts),sha256=hashlib.sha256((p/'native-pose.csv').read_bytes()).hexdigest(),cases=cases,note='Actual input stream only independently replayed, no native result poses supplied.')
(p/'NATIVE-PROFILES-RESULT.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
