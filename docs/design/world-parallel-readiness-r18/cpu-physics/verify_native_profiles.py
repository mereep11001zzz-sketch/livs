"""Verify all independently replayed native command inputs up to each cut."""
from pathlib import Path
from collections import defaultdict
import csv,json,hashlib
P=Path(__file__).resolve().parent; f=P/'results/native-pose.csv'
rows={};counts=defaultdict(int)
for r in csv.DictReader(f.open()):
 k=r['case'],int(r['tick']),int(r['body']);phase=r.pop('phase')
 if phase=='continuous':assert k not in rows;rows[k]=r
 else:assert rows[k]==r,(k,phase);counts[k[0],phase]+=1
cases={n:max(t for a,t,b in rows if a==n) for n in sorted(set(a for a,t,b in rows))}
assert len(rows)==sum(3*(x+1) for x in cases.values())
assert sum(z for (n,ph),z in counts.items() if ph=='replay')==len(rows)
cuts=[(n,int(ph.split('-')[1]),z) for (n,ph),z in counts.items() if ph.startswith('restore-')]
assert all(z==3*(cases[n]-t) for n,t,z in cuts)
out=dict(continuous_rows=len(rows),replay_rows=len(rows),restore_cuts=len(cuts),restore_rows=sum(z for _,_,z in cuts),sha256=hashlib.sha256(f.read_bytes()).hexdigest(),cases=cases,note='Independent command-only actual physical traces; authority checked separately.')
(P/'results/NATIVE-PROFILES-RESULT.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
