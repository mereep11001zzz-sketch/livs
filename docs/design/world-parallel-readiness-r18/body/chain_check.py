import pathlib,json,numpy as np,hashlib
D=pathlib.Path(__file__).parent;rows=[]
for n in (120,240,480):
 f=D/f'R18-strict-{n}.json';a=D/f'AUDIT-strict-{n}.json';c=D/f'COUPLING-{n}.json'
 if not f.exists():continue
 r=json.load(open(f));A=json.load(open(a)) if a.exists() else None;C=json.load(open(c)) if c.exists() else None;active=[h for p in r['phases'] for h in p['history'] if h['active'][2]];gap=max(abs(h['actual_hand_gap_m']) for h in active) if active else None
 td=max(np.max(abs((np.array(h['hand_center_m'])-np.array(h['corner_points'])[8:].mean(0))[[0,2]])) for h in active) if active else None
 hold=next((p for p in r['phases'] if p['name']=='hold'),None);last=r['phases'][-1];ev=r['events'];act=[e for e in ev if e['contact']=='palm' and e['type']=='activation'];rel=[e for e in ev if e['contact']=='palm' and e['type']=='release'];dw=last['history'][-max(1,int(n*.5/last['duration_s'])):];prior=json.load(open(D.parents[1]/'parallel-r17/body'/f'R17-optimized-fast-0.25-new-{n}.json'))
 hp=np.array([h['hand_center_m'] for h in hold['history']]) if hold and hold['history'] else np.empty((0,3));drift=float(np.max(abs(hp-hp[0]))) if len(hp) else None
 inside_margin=min(min(h['hand_center_m'][0]-.035-.7,1.5-h['hand_center_m'][0]-.035,.7-abs(h['hand_center_m'][2])-.025) for h in active) if active else None
 chk=dict(active_palm_inside_table=inside_margin is not None and inside_margin>=0,hold_palm_drift=drift is not None and drift<=1e-6,route_complete=r['completed'],hold_pass=r['hold_pass'],terminal_pass=r['terminal_pass'],strict_palm_gap=gap is not None and gap<=1e-10,strict_palm_tangent=td is not None and td<=1e-9,contact_events=len(act)==1 and len(rel)==1 and act[0]['phase']=='contact' and rel[0]['phase']=='release',zero_reset=all(e['position_reset']==0 for e in ev),continuous_audit=bool(A and A['strict_full_pass']),coupling_audit=bool(C and C['checks']==C['passes'] and C['peak_arm_coupled_generalized_force_N']>0),prior_exact=np.array_equal(r['initial_q'][:9],prior['endpoint']) and np.array_equal(r['initial_v'][:9],prior['velocity']))
 rows.append(dict(n=n,checks=chk,pass_=all(chk.values()),active_palm_min_table_margin_m=inside_margin,hold_palm_drift_m=drift,actual_palm_gap_max_m=gap,actual_palm_tangent_patch_error_max_m=td,activation=act,release=rel,hold_final_force_N=hold['history'][-1]['normal_force_N'] if hold and hold['history'] else None,terminal_q=r['endpoint'],terminal_hand_center_m=last['history'][-1]['hand_center_m'],terminal_hand_gap_m=last['history'][-1]['actual_hand_gap_m'],dwell_body_max_speed_m_s=max(np.max(abs(np.array(h['v'][:9]))) for h in dw),dwell_arm_max_speed_rad_s=max(np.max(abs(np.array(h['v'][9:]))) for h in dw),peak_body_arm_force_difference_N=C['peak_external_force_difference_N'] if C else None,physical_model_seconds=sum(p['duration_s'] for p in r['phases'])))
ref=next((r for r in rows if r['n']==480),None)
for r in rows:
 d=np.array(r['terminal_q'])-np.array(ref['terminal_q']) if ref else None;r['body_delta_480_m']=float(np.max(abs(d[:9]))) if d is not None else None;r['arm_delta_480_rad']=float(np.max(abs(d[9:]))) if d is not None else None
 r['hand_delta_480_m']=float(np.max(abs(np.array(r['terminal_hand_center_m'])-np.array(ref['terminal_hand_center_m'])))) if ref else None
conv=len(rows)==3 and all(r['pass_'] and r['body_delta_480_m']<=.0001 and r['hand_delta_480_m']<=.0001 and r['arm_delta_480_rad']<=.001 for r in rows)
if conv:
 for e in ('activation','release'):
  ts=[r[e][0]['time_s'] for r in rows];conv&=max(ts)-min(ts)<=.05
 hf=[r['hold_final_force_N'][2] for r in rows];conv&=max(hf)-min(hf)<=.1
S=dict(rows=rows,convergence_pass=bool(conv),actual_full_human=0,actual_same_Liv_physical_contact=0,production_authorization=False)
(D/'R18-CHAIN-CHECK.json').write_text(json.dumps(S,indent=2,default=lambda x:x.item())+'\n');print([(r['n'],r['pass_'],[k for k,v in r['checks'].items() if not v]) for r in rows],conv)
