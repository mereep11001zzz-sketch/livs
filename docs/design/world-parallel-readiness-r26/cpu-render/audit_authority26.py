#!/usr/bin/env python3
"""Cross-check actual committed D physics vs authority decisions. Image never proves authorization."""
import pathlib,json,sys,math
def rnd(v):return math.floor(v+.5)if v>=0 else math.ceil(v-.5)
p=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);spec=json.loads((pathlib.Path(__file__).parent/'NATIVE-PROFILES.json').read_text())
reports=[];errors=[]
for f in spec:
 n=f['name'];trace=[json.loads(l)for l in(p/'evidence'/n/'trace.jsonl').read_text().splitlines()]
 mode=[0]*4;sample_fails=[0]*4;actual_active=actual_protect=lowered=positive=0;onsets=[0,0];bonsets=[0,0];credit_errors=0;contact_sample_failures=0;lastgate={};gate_accepted_ticks=0;contact_strict_fail_ticks=[];prev=None;last_mode=0;first_active_after_stop=[];stop_seen=False;protectwork=0.;maxbrake=maxdown=maximpact=0
 for t in trace:
  if not t['advanced']:continue
  a=t['actual_state'];c=t['cmd'];m=int(a[92]);mode[m]+=1
  actual_active+=a[93]>0;actual_protect+=a[104]>0;lowered+=bool(a[101])
  w=rnd((a[96]+a[97])*1e6);br=rnd(max(math.hypot(a[68],a[69]),math.hypot(a[70],a[71]))*1000);down=rnd(a[102]*1000)
  imp=rnd(.5*(a[42]/9.81)*a[102]*a[102]*1e6)if a[7]+a[8]>0 else 0
  if int(c[16])!=m or t['mode']!=m:errors.append([n,t['tick'],'mode'])
  if (w,br,down,imp)!=(t['work_uJ'],t['brake_mN'],t['down_mm_s'],t['impact_proxy_uJ']):errors.append([n,t['tick'],'physical safety ledger'])
  gate=t['sessions'][-1]['contact_gate']if t['sessions'] else []
  ready=bool(a[106]==1 and a[124]==1 and a[125]==1 and a[1]>.80 and a[7]+a[8]<.1 and a[5]>0 and a[6]>0 and a[43]>-.06 and a[53]>-.06 and a[46]<.01 and a[56]<.01)
  static=bool(a[1]>.90 and abs(a[3])<.001 and abs(a[4])<.005)
  if t['support_ready'] and not ready or ready and static and not t['support_ready']:errors.append([n,t['tick'],'support_ready base and static'])
  if m in (2,3):stop_seen=True
  if m==1 and last_mode!=1 and prev is not None:
   b=prev['actual_state'];settled=bool(b[1]>.90 and abs(b[3])<.001 and abs(b[4])<.005)
   if stop_seen:first_active_after_stop.append({'tick':t['tick'],'previous_y':b[1],'previous_vy':b[3],'previous_omega':b[4],'settled_before':settled});stop_seen=False
   if not settled:errors.append([n,t['tick'],'active before actual vertical settled'])
  last_mode=m;prev=t
  if len(gate)==24:
   sid=gate[0];pg=lastgate.get(sid)
   if pg:
    if gate[8]>pg[8] and (m!=1 or t['contact_sample']!=0 or gate[5]!=4):errors.append([n,t['tick'],'contact credit without accepted actual move'])
    if gate[12]-pg[12] not in (0,int(a[110])) or gate[13]-pg[13] not in (0,int(a[111])):errors.append([n,t['tick'],'contact epoch onset mismatch'])
    if gate[20]-pg[20] not in (0,int(a[131])) or gate[21]-pg[21] not in (0,int(a[132])):errors.append([n,t['tick'],'bench epoch onset mismatch'])
   lastgate[sid]=gate
   if t['contact_sample']!=0:contact_sample_failures+=1
   if t['contact_sample']==0:gate_accepted_ticks+=1
   if gate[5]==7 and (a[110]+a[111]+a[131]+a[132])>0:contact_strict_fail_ticks.append(t['tick'])
  onsets[0]+=int(a[110]);onsets[1]+=int(a[111]);bonsets[0]+=int(a[131]);bonsets[1]+=int(a[132])
  if m==1 and t['contact_move_rc']!=[0,0]:errors.append([n,t['tick'],'contact move permission'])
  if m in (2,3) and t['contact_protect_rc']!=[0,0]:errors.append([n,t['tick'],'contact protect permission'])
  if m==1 and (t['safety_rc']!=[0,0] or t['move_rc']!=[0,0] or not t['predicted_feasible'] or t['observed_route']!=0):errors.append([n,t['tick'],'active permission'])
  if m in (2,3):
   if t['protect_rc']!=[0,0]:errors.append([n,t['tick'],'protect permission'])
   if a[96]+a[97]>1e-9:positive+=1
   protectwork+=a[96]+a[97];maxbrake=max(maxbrake,br);maxdown=max(maxdown,down);maximpact=max(maximpact,imp)
  sample_fails[m]+=bool(t['safety_sample'])
 # Inspect the entire requested protective sequence, not only accepted mode2/3 ticks.
 # A policy downgrade to passive mode0 can otherwise hide dangerous physical free-fall.
 episodes=[];segment=[]
 def finish(seg):
  if not seg:return
  q=[v for v in seg if v['advanced']];lower=next((j for j,v in enumerate(q)if v['actual_state'][101]),None)
  pre=q[:lower+1]if lower is not None else q
  peak=max((v['down_mm_s']for v in pre),default=0);impact=max((v['impact_proxy_uJ']for v in pre),default=0)
  uncontrolled=[v['tick']for v in pre if v['mode']==0 and abs(v['actual_state'][3])>.2 and not v['actual_state'][101]]
  episodes.append({'first_tick':q[0]['tick'],'last_tick':q[-1]['tick'],'settled_tick':q[lower]['tick']if lower is not None else None,'mode_counts':[sum(v['mode']==m for v in pre)for m in range(4)],'peak_abs_vertical_mm_s':peak,'peak_impact_proxy_uJ':impact,'passive_fall_ticks':uncontrolled})
 for v in trace:
  if v['advanced'] and v['action']=='H':segment.append(v)
  elif segment:finish(segment);segment=[]
 finish(segment)
 end=trace[-1];groups=[s.get('group',[])for s in end.get('sessions',[])]
 reports.append({'name':n,'modes':mode,'active_ticks':actual_active,'protect_ticks':actual_protect,'lowered_ticks':lowered,'protect_work_J':protectwork,'positive_protect_work_ticks':positive,'max_protect_brake_mN':maxbrake,'max_protect_abs_vertical_mm_s':maxdown,'max_impact_proxy_uJ':maximpact,'safety_sample_nonzero_by_mode':sample_fails,'outcomes':[g[6]for g in groups if len(g)>6],'requested_protection_episodes':episodes,'actual_onsets':onsets,'actual_bench_onsets':bonsets,'contact_sample_nonzero':contact_sample_failures,'contact_accepted_ticks':gate_accepted_ticks,'strict_fail_onset_ticks':contact_strict_fail_ticks,'final_contact_gate':[s.get('contact_gate',[])for s in end.get('sessions',[])],'first_active_after_stop':first_active_after_stop})
out.write_text(json.dumps({'profiles':reports,'errors':errors},indent=2)+'\n');print('cases',len(reports),'errors',len(errors));assert not errors
