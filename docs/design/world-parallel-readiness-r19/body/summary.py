import pathlib,json,hashlib,numpy as np
D=pathlib.Path(__file__).parent;rows=[]
import sys
case=sys.argv[1] if len(sys.argv)>1 else "selected"
for n in (120,240,480):
 f=D/f'R19-{case}-{n}.json';a=D/f'AUDIT-{case}-{n}.json'
 if not f.exists():continue
 r=json.load(open(f));A=json.load(open(a)) if a.exists() else None;hh=[h for ph in r['phases'] for h in ph['history']];active=[h for h in hh if h['active']];hold=next((p for p in r['phases'] if p['name']=='hold'),None);last=r['phases'][-1];ev=r['events'];dwell=last['history'][-max(1,int(n*.5/2.4)):];prior=json.load(open(D.parents[1]/'parallel-r18/body'/f'R18-strict-{n}.json'))
 gap=max(max(abs(h['actual_gap_min_m']),abs(h['actual_gap_max_m'])) for h in active) if active else None
 hp=np.array([h['palm_center'] for h in hold['history']]) if hold and hold['history'] else np.empty((0,3));drift=float(np.max(abs(hp-hp[0]))) if len(hp) else None;angles=[h['q'][13] for h in hh]
 old=json.load(open(D/f'R19-selected-{n}.json')) if case=='gentle' else None
 prefix_ok=old is None or r['phases'][:3]==old['phases'][:3]
 chk=dict(exact_prefix=prefix_ok,route_complete=r['completed'],hold_pass=r['hold_pass'],terminal_pass=r['terminal_pass'],strict_gap=gap is not None and gap<=1e-10,hold_drift=drift is not None and drift<=1e-6,rotation_range=max(angles)>=.24 and min(angles)<=-.19,exact_prior=np.array_equal(r['initial_q'][:13],prior['endpoint']) and np.array_equal(r['initial_v'][:13],prior['velocity']),events=len(ev)==2 and ev[0]['phase'] in ('contact','preload') and ev[0]['type']=='activation' and ev[1]['phase']=='release' and ev[1]['type']=='release',no_reset=all(e['position_reset']==0 for e in ev),audit=bool(A and A['strict_full_pass']))
 rows.append(dict(n=n,checks=chk,pass_=all(chk.values()),steps=len(hh),q_endpoint=r['endpoint'],palm_endpoint=last['history'][-1]['palm_center'],angles_rad=[min(angles),max(angles)],gap_m=gap,hold_drift_m=drift,events=ev,hold_final_forces_N=hold['history'][-1]['forces'] if hold and hold['history'] else None,peak_wrist_contact_torque_Nm=max(abs(h['palm_contact_generalized_wrist_Nm']) for h in hh),peak_palm_center_contact_moment_Nm=max(abs(h['palm_contact_moment_C_Nm']) for h in hh),terminal_body_speed_m_s=max(np.max(np.abs(h['v'][:9])) for h in dwell),terminal_angle_speed_rad_s=max(np.max(np.abs(h['v'][9:])) for h in dwell),audit_checks=A['checks'] if A else 0,audit_passes=A['passes'] if A else 0,continuous_intervals=A['continuous_intervals'] if A else 0))
ref=next((r for r in rows if r['n']==480),None)
for r in rows:
 d=np.array(r['q_endpoint'])-np.array(ref['q_endpoint']) if ref else None;r['body_delta_480_m']=float(np.max(abs(d[:9]))) if d is not None else None;r['arm_wrist_delta_480_rad']=float(np.max(abs(d[9:]))) if d is not None else None;r['palm_delta_480_m']=float(np.max(abs(np.array(r['palm_endpoint'])-ref['palm_endpoint']))) if ref else None
conv=len(rows)==3 and all(r['pass_'] and r['body_delta_480_m']<=.0001 and r['palm_delta_480_m']<=.0001 and r['arm_wrist_delta_480_rad']<=.001 for r in rows)
if conv:
 for i in (0,1):
  times=[r['events'][i]['time_s'] for r in rows];conv&=max(times)-min(times)<=.05
 hf=[r['hold_final_forces_N'][2][1] for r in rows];conv&=max(hf)-min(hf)<=.1
neg=[]
for f in D.glob('R19-*-negative-*.json'):
 r=json.load(open(f));neg.append(dict(file=f.name,steps=sum(p['accepted_steps'] for p in r['phases']),completed=r['completed'],target_angle_rad=-.9 if 'tilted' in f.name else None,achieved_angle_rad=r['endpoint'][13],target_angle_reached=abs(r['endpoint'][13]+.9)<.01 if 'tilted' in f.name else None,failure=r['phases'][-1]['first_fail']))
C=json.load(open(D/'R19-CONTROLS.json'));data=dict(rows=rows,convergence_pass=bool(conv),analytic_controls_pass=sum(x['pass_'] for x in C['checks']),analytic_controls_total=len(C['checks']),negatives=neg,actual_human=0,actual_same_Liv_body=0,production_authorization=False)
(D/f'R19-CHAIN-CHECK-{case}.json').write_text(json.dumps(data,indent=2)+'\n');print([(r['n'],r['pass_'],[k for k,v in r['checks'].items() if not v]) for r in rows],conv,neg)
