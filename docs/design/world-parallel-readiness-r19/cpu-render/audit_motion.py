#!/usr/bin/env python3
"""Independent identity, causal ledger and physical motion checks, not solver validation."""
from pathlib import Path
import sys,json,csv,math,hashlib
C=Path(sys.argv[1]); OUT=Path(sys.argv[2]); profiles={}; reference=None
for n in json.loads((Path(__file__).parent/'NATIVE-PROFILES.json').read_text()):
 p=C/'evidence'/n['name']/'render-ledger.tsv'
 rows=list(csv.DictReader(p.open(),delimiter='\t'));assert rows
 times=[];poses=[[],[],[],[]];all_ids=[];origins=[]
 for r in rows:
  t=int(r['tick']);q=int(r['world_q']);times.append((t,q));origins.append(q-24*t)
  assert r['player_id']==r['body2_id'] and int(r['same_entity_player'])==1 and r['peer_id']==r['body5_id'] and int(r['same_entity_peer'])==1
  assert int(r['player_x_mm'])==round(float(r['body2_x_mm'])) and int(r['player_z_mm'])==round(float(r['body2_z_mm']))
  assert int(r['peer_x_mm'])==round(float(r['body5_x_mm'])) and int(r['peer_z_mm'])==round(float(r['body5_z_mm']))
  ids=[r[f'body{i}_id'] for i in range(6)];assert len(set(ids))==6
  all_ids.append(ids)
  for i in range(6):
   v=[float(r[f'body{i}_{k}']) for k in ['x_mm','y_mm','z_mm','qx','qy','qz','qw']]
   assert all(map(math.isfinite,v)) and abs(sum(x*x for x in v[3:])-1)<1e-4
   if i in (3,4,2,5):poses[(3,4,2,5).index(i)].append(v)
 assert len(set(origins))==1 and all(b==a+1 and d==c+24 for (a,c),(b,d) in zip(times,times[1:]))
 assert all(x==all_ids[0] for x in all_ids)
 by_tick={int(r['tick']):r for r in rows};trace_count=0
 for line in (p.parent/'trace.jsonl').read_text().splitlines():
  x=json.loads(line);r=by_tick[x['tick']];assert x['clock'][2]==int(r['world_q'])
  assert x['player']==[int(r['player_x_mm']),int(r['player_z_mm'])] and x['peer']==[int(r['peer_x_mm']),int(r['peer_z_mm'])]
  assert x['design']=='design:household-box:v1'
  gap=math.dist([float(r['body2_x_mm']),float(r['body2_z_mm'])],[float(r['body5_x_mm']),float(r['body5_z_mm'])]);assert abs(gap-x['actual_gap_mm'])<1e-8
  for i,body in enumerate(x['bodies']):
   assert body['id']==r[f'body{i}_id'] and body['pose']==[float(r[f'body{i}_{k}']) for k in ['x_mm','y_mm','z_mm','qx','qy','qz','qw']]
  assert len(x['bodies'])==6
  trace_count+=1
 def motion(xs):
  d=[math.dist(a[:3],b[:3]) for a,b in zip(xs,xs[1:])]
  return {'start_pose':xs[0],'end_pose':xs[-1],'translation_mm':math.dist(xs[0][:3],xs[-1][:3]),'path_mm':sum(d),'max_step_mm':max(d,default=0),'moved_frames_gt_0.01mm':sum(x>.01 for x in d),'max_rotation_component_delta':max(abs(a-b) for x in xs for a,b in zip(xs[0][3:],x[3:]))}
 profiles[p.parent.name]={'rows':len(rows),'trace_rows':trace_count,'first_tick':times[0][0],'last_tick':times[-1][0],'world_q_first':times[0][1],'world_q_last':times[-1][1],'body_ids':all_ids[0],'A':motion(poses[0]),'B':motion(poses[1]),'Aya':motion(poses[2]),'Ren':motion(poses[3]),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
OUT.write_text(json.dumps({'profiles':profiles,'ledger_rows':sum(x['rows'] for x in profiles.values()),'trace_rows':sum(x['trace_rows'] for x in profiles.values())},indent=2)+'\n')
