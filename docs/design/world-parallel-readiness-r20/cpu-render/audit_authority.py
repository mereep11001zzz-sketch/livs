#!/usr/bin/env python3
"""Independent read-only correlation of pose rows with actual authority outcomes, never infer receipt from pixels."""
from pathlib import Path
import json,csv,sys,math,hashlib
C=Path(sys.argv[1]);O=Path(sys.argv[2]);E=C/'evidence'
def read(n):return [json.loads(l) for l in (E/n/'trace.jsonl').read_text().splitlines()]
def pose(x):return [(b['id'],b['pose']) for b in x['bodies']]
def ticks(n):return list(csv.DictReader((E/n/'render-ledger.tsv').open(),delimiter='\t'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report={}
for n in ('A-handoff20','A-handoff-nodrive20','A-coop20','A-coop-one20','A-coop-no-consent20','A-auto-cross20','A-cross-control20','B-other20'):
 r=read(n);ledger=ticks(n);bytick={int(x['tick']):x for x in ledger};same_tick=0;trans=[]
 for i,x in enumerate(r):
  q=bytick[x['tick']]
  for j,b in enumerate(x['bodies']):
   assert b['id']==q[f'body{j}_id'] and b['pose']==[float(q[f'body{j}_{k}']) for k in ('x_mm','y_mm','z_mm','qx','qy','qz','qw')]
  if i and r[i-1]['tick']==x['tick']:
   assert pose(r[i-1])==pose(x);same_tick+=1
  if i and (r[i-1]['coop']!=x['coop'] or r[i-1]['proofs']!=x['proofs']) and not x.get('advanced'):
   assert pose(x)==pose(r[i-1]) if r[i-1]['tick']==x['tick'] else True
   trans.append({'tick':x['tick'],'action':x['action'],'result':x['result'],'rc':x['rc'],'coop':x['coop'],'members':x['members'],'proofs':x['proofs']})
 end=r[-1];gaps=[math.hypot(float(q['body2_x_mm'])-float(q['body5_x_mm']),float(q['body2_z_mm'])-float(q['body5_z_mm'])) for q in ledger]
 report[n]={'trace_rows':len(r),'physical_states':len(ledger),'same_tick_pose_checks':same_tick,'final_proofs':end['proofs'],'final_coop':end['coop'],'final_members':end['members'],'nonadvance_transitions':trans,'min_actual_actor_gap_mm':min(gaps),'first_image_sha256':sha(E/n/'render-first.ppm'),'last_image_sha256':sha(E/n/'render-last.ppm'),'ledger_sha256':sha(E/n/'render-ledger.tsv')}
# One physical instance transferred under distinct authority and fresh receipt.
h=report['A-handoff20'];proof=[p for p in h['final_proofs'] if p['object']==101];assert len(proof)>=2 and {p['actor'] for p in proof}=={1,2}
# Do not set acceptance based on images: exact outcomes compared to trace authority records only.
report['summary']={'handoff_receipts':[(p['actor'],p['object'],p['token'],p['receipt']) for p in proof],
 'coop_outcome':report['A-coop20']['final_coop'][9],
 'one_actor_outcome':report['A-coop-one20']['final_coop'][9],
 'no_consent_outcome':report['A-coop-no-consent20']['final_coop'][9],
 'same_tick_pose_checks':sum(x['same_tick_pose_checks'] for x in report.values()),
 'scope':'poses/image never establish authority; only actual trace proof records'}
O.write_text(json.dumps(report,indent=2)+'\n')
