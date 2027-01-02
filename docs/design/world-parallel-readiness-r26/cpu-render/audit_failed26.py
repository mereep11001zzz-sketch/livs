#!/usr/bin/env python3
"""Retain independent failure episode diagnostics, whether renderer exact or not."""
import pathlib,json,sys,math,hashlib
E=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);result=[]
for name in ('initial-protect26','second-protect26','protect26'):
 p=E/name/'trace.jsonl'
 if not p.exists():continue
 t=[x for x in map(json.loads,p.open())if x['advanced'] and x['action']=='H']
 j=next((i for i,v in enumerate(t)if v['actual_state'][101]),len(t)-1);q=t[:j+1]
 if not q:continue
 trace=list(map(json.loads,p.open()));end=trace[-1];s=end['sessions'][-1]
 post=[x for x in trace if x['advanced']and x['tick']>1600]
 result.append({'case':name,'trace_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'first_settled_tick':q[-1]['tick']if q[-1]['actual_state'][101]else None,'pre_settle_mode_counts':[sum(v['mode']==i for v in q)for i in range(4)],'max_abs_vertical_speed_m_s':max(v['actual_state'][102]for v in q),'actual_bench_peak_N':max(v['actual_state'][128]for v in q),'actual_bench_onset_m_s':max(max(v['actual_state'][129:131])for v in q),'passive_fall_ticks':[v['tick']for v in q if v['mode']==0 and abs(v['actual_state'][3])>.2 and not v['actual_state'][101]],'hand_onsets_after1600':[sum(v['actual_state'][110+i]for v in post)for i in range(2)],'final_contact_gate':s['contact_gate'],'final_pos_m':end['actual_state'][64:66],'outcome':s['group'][6]})
out.write_text(json.dumps(result,indent=2)+'\n');print(len(result))
