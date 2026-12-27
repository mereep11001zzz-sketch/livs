import json,copy
from pathlib import Path
import ledger as l
P=Path(__file__).resolve().parent
s=copy.deepcopy(l.SEED);previous=l.GENESIS;last=-1;count=0
for count,line in enumerate(open(P/'heldout-events.jsonl'),1):
 r=json.loads(line);c=json.loads(r['command']);result=json.loads(r['result'])
 assert r['seq']==count and r['previous_hash']==previous and l.sha(c)==r['cmd_hash'] and l.canonical(c)==r['command']
 s,expected=l.apply(s,c,last)
 if expected['status']=='accepted':last=c['now_min']
 expected.update(seq=count,request_id=c['request_id'])
 assert expected==result and r['state_hash']==l.sha(s)
 previous=l.event_digest(count,r['request_id'],r['cmd_hash'],previous,result,r['state_hash'])
 assert previous==r['event_hash']
v=json.load(open(P/'heldout-state.json'));a=json.load(open(P/'trusted-anchor.json'))
assert count==v['seq']==a['seq'] and previous==v['head_hash']==a['head_hash'] and s==v['state'] and l.sha(s)==v['state_hash']
out={'events_replayed_without_sqlite':count,'state_hash':l.sha(s),'head_hash':previous,'matches_snapshot_and_anchor':True}
(P/'export-replay-result.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
