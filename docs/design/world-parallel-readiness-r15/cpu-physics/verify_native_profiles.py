import csv,json,hashlib,sys
from pathlib import Path
from collections import defaultdict
p=Path(sys.argv[1]);rows={};counts=defaultdict(int)
for r in csv.DictReader((p/'native-pose.csv').open()):
    key=(r['case'],int(r['tick']),int(r['body']))
    phase=r.pop('phase')
    if phase=='continuous':assert key not in rows;rows[key]=r
    else:assert rows[key]==r,(key,phase);counts[(key[0],phase)]+=1
n=len(rows);assert n==5*401*2 and all(counts[c,'replay']==802 for c in ('A-main','A-static','A-stationary','A-approve','A-ordinary-yield'))
cuts=[(c,int(phase.split('-')[1]),v) for (c,phase),v in counts.items() if phase.startswith('restore-')]
assert all(v==2*(400-t) for c,t,v in cuts)
info=dict(continuous_rows=n,replay_rows=n,restore_cuts=len(cuts),restore_rows=sum(v for c,t,v in cuts),sha256=hashlib.sha256((p/'native-pose.csv').read_bytes()).hexdigest(),note='Five fixed native input profiles, independent backend exact replay; compare actual native trace in root audit.')
(p/'NATIVE-PROFILES-RESULT.json').write_text(json.dumps(info,indent=2)+'\n');print(info)
