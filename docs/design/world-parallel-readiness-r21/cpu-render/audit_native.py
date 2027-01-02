#!/usr/bin/env python3
"""Read-only actual pose/clock/config/output and display cadence audit; does not adjudicate physical solver or authority."""
from pathlib import Path
import json,csv,sys,math,hashlib
C=Path(sys.argv[1]);O=Path(sys.argv[2]);R=Path(__file__).parent;E=C/'evidence'
spec=json.load(open(R/'NATIVE-PROFILES.json'))
fields=['physical_tick','z_m','theta_rad','vz_m_s','omega_rad_s','avg_left_N','avg_right_N','avg_bench0_N','avg_bench1_N','last_left_N','last_right_N','last_bench0_N','last_bench1_N','fraction_left','fraction_right','energy_J']
cmd=['x_left_m','cap_left_N','x_right_m','cap_right_N']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def same(a,b):return a==b
reports={};causal=[]
for s in spec:
 n=s['name'];d=E/n;rows=list(csv.DictReader((d/'render-ledger.tsv').open(),delimiter='\t'));trace=[json.loads(l)for l in (d/'trace.jsonl').read_text().splitlines()]
 by={int(q['tick']):q for q in rows};origin=int(rows[0]['world_q'])-24*int(rows[0]['tick'])
 assert len(rows)==len(by);same_tick=0;force_checks=0
 for i,q in enumerate(rows):
  t=int(q['tick']);assert int(q['world_q'])==origin+24*t and float(q['physical_tick'])==t
  if i:assert t==int(rows[i-1]['tick'])+1
  v=[float(q[k]) for k in fields];assert all(map(math.isfinite,v))
  xL,cl,xR,cr=[float(q[k]) for k in cmd];assert 0<=xL<xR<=1 and cl>=0 and cr>=0
  for j,(x,c) in enumerate([(xL,cl),(xR,cr)]):
   assert 0<=v[5+j]<=c+1e-7 and 0<=v[9+j]<=c+1e-7 and 0<=v[13+j]<=1
   height=v[1]+(x-.7)*math.sin(v[2])
   if v[9+j]>1e-6:assert height<1+1e-7
   force_checks+=1
  for j,x in enumerate([0.,1.]):
   assert v[7+j]>=0 and v[11+j]>=0
   if v[11+j]>1e-6:assert v[1]+(x-.7)*math.sin(v[2])<.4+1e-7
   force_checks+=1
 for i,x in enumerate(trace):
  q=by[x['tick']];v=[float(q[k]) for k in fields];assert x['actual_state']==v and x['clock'][2]==int(q['world_q'])
  if x['advanced']:assert x['cmd']==[float(q[k])for k in cmd]
  if i and x['tick']==trace[i-1]['tick']:
   assert x['actual_state']==trace[i-1]['actual_state'];same_tick+=1
 meta=json.load(open(d/'render-stats.json'));assert meta['rgb_id_graphic_depth_mismatch']==0
 ticks=len(rows)-1;assert meta['frames']==(1+ticks*meta['cadence'] if meta['cadence'] else 2)
 end=rows[-1];last=trace[-1];reports[n]={'states':len(rows),'trace_rows':len(trace),'same_tick_pose_checks':same_tick,'force_geometry_checks':force_checks,'render_metadata':meta,'end_state':[float(end[k])for k in fields],'applied':[float(end[k])for k in cmd],'sessions':last['sessions'],'images':{f:sha(d/f)for f in ('render-first.ppm','render-last.ppm')}}
 if s['commands']=='support-normal-r21.txt':
  b=E/'support-normal21'
  files=['state.txt','state.txt.sha256','support.bin','sync.bin','trace.jsonl','render-ledger.tsv','task-stats.json']
  if meta['overlay']==1:files+=['render-first.ppm','render-last.ppm']
  for f in files:
   h=sha(b/f);assert h==sha(d/f),(n,f);causal.append({'profile':n,'file':f,'sha256':h})
O.write_text(json.dumps({'profiles':reports,'ledger_rows':sum(x['states']for x in reports.values()),'trace_rows':sum(x['trace_rows']for x in reports.values()),'same_tick_pose_checks':sum(x['same_tick_pose_checks']for x in reports.values()),'force_geometry_checks':sum(x['force_geometry_checks']for x in reports.values()),'causal_compares':len(causal),'causal':causal},indent=2)+'\n')
