#!/usr/bin/env python3
from pathlib import Path
import json,csv,sys,hashlib
from audit_geometry26 import one
C=Path(sys.argv[1]);O=Path(sys.argv[2]);R=Path(__file__).parent
spec=json.load(open(R/'NATIVE-PROFILES.json'));reports={};causal=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for s in spec:
 n=s['name'];d=C/'evidence'/n;rows=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'));trace=[json.loads(l)for l in (d/'trace.jsonl').read_text().splitlines()]
 by={int(x['tick']):x for x in rows};assert len(by)==len(rows)
 same=0;adv=0
 for i,x in enumerate(trace):
  q=by[x['tick']];assert x['actual_state']==[float(q[f'state{k}'])for k in range(136)] and x['clock'][2]==int(q['world_q'])
  if x['advanced']:assert x['cmd']==[float(q[f'cmd{k}'])for k in range(17)];adv+=1
  if i and x['tick']==trace[i-1]['tick']:assert x['actual_state']==trace[i-1]['actual_state'];same+=1
 assert adv==len(rows)-1
 rect=[]
 for line in (d/'fixture.txt').read_text().splitlines():
  z=line.split()
  if z and z[0]=='R':rect.append(tuple(float(v)/1000 for v in z[1:]))
 g=one(d/'render-ledger.tsv',rect);assert not g['errors'] and not g['body_chord_obstacle_hits'] and not g['hand_chord_obstacle_hits']
 meta=json.load(open(d/'render-stats.json'));assert meta['rgb_id_graphic_depth_mismatch']==0
 assert meta['frames']==(1+adv*meta['cadence'] if meta['cadence'] else 2)
 reports[n]={'states':len(rows),'trace_rows':len(trace),'same_tick_pose_checks':same,'advanced':adv,'render_metadata':meta,'geometry':g,'end_state':trace[-1]['actual_state'],'sessions':trace[-1]['sessions']}
 if n=='protect26' or n.startswith('r26-'):
  b=C/'evidence/protect26'
  files=['state.txt','state.txt.sha256','physical.bin','sync.bin','grasp.bin','safety.bin','contact.bin','fixture.txt','trace.jsonl','render-ledger.tsv','task-stats.json','plan-26001.json']
  if meta['overlay']==1:files+=['render-first.ppm','render-last.ppm']
  for f in files:
   h=sha(b/f);assert h==sha(d/f),(n,f);causal.append({'profile':n,'file':f,'sha256':h})
O.write_text(json.dumps({'profiles':reports,'ledger_rows':sum(x['states']for x in reports.values()),'trace_rows':sum(x['trace_rows']for x in reports.values()),'same_tick_pose_checks':sum(x['same_tick_pose_checks']for x in reports.values()),'causal_compares':len(causal),'causal':causal},indent=2)+'\n')
print(sum(x['states']for x in reports.values()),sum(x['trace_rows']for x in reports.values()),sum(x['same_tick_pose_checks']for x in reports.values()),len(causal))
