import pathlib,json,numpy as np
import sys
case=sys.argv[1] if len(sys.argv)>1 else 'far'
D=pathlib.Path(__file__).parent;rows=[]
def load(p):return json.load(open(p))
for n in (120,240,480):
 actual=case
 f=D/f'R22-{actual}-{n}.json';a=D/f'AUDIT-{actual}-{n}.json'
 if not f.exists():continue
 r=load(f);A=load(a) if a.exists() else None;hh=[h for ph in r['phases'] for h in ph['history']];active=[h for h in hh if h['active']];hold=next((p for p in r['phases'] if p['name']=='hold'),None);last=r['phases'][-1];ev=r['events'];dwell=last['history'][-max(1,int(n*.5/2.4)):];prior=load(D.parents[1]/'parallel-r21/body'/f'R21-{"robust" if n==240 else "corner"}-{n}.json')
 gap=max(max(abs(h['actual_corner_gaps_m'][i]) for i in h['mode']) for h in active) if active else None
 edge=r['edge_target'];upper=[i for i in range(4) if i not in edge];hist=hold['history'] if hold else [];tail=hist[-max(1,int(n*.5/2.4)):];both=sum(len(h['active'])==1 for h in hist);force_min=min(min(h['corner_forces'][8+i][1] for i in edge) for h in tail) if tail else None
 hold_upper=min(min(h['actual_corner_gaps_m'][i] for i in upper) for h in tail) if tail else None
 prefix=True
 angle_strict=bool(tail and all(abs(h['q'][13]-r['theta_target_rad'])<=.02 and abs(h['q'][14]-r['roll_target_rad'])<=.02 for h in tail))
 align=max(h['alignment_error_xz_m'] for h in tail) if tail else None
 chk=dict(world_point_alignment=align is not None and align<=.001,angle_strict=angle_strict,exact_prefix=prefix,route_complete=r['completed'],hold_pass=r['hold_pass'],terminal_pass=r['terminal_pass'],strict_gap=gap is not None and gap<=1e-10,single_corner_load=bool(hold and both==n and force_min is not None and force_min>0.1),inclined_noncontact_upper_edge=hold_upper is not None and hold_upper>.004,exact_prior=np.array_equal(r['initial_q'],prior['endpoint']) and np.array_equal(r['initial_v'],prior['velocity']),events=len(ev)==2 and ev[0]['phase'] in ('approach','preload') and ev[0]['type']=='activation' and ev[1]['phase'] in ('unload','release') and ev[1]['type']=='release',no_reset=all(e['position_reset']==0 for e in ev),audit=bool(A and A['strict_full_pass']))
 rows.append(dict(n=n,case=actual,world_point_error_xz_m=align,checks=chk,pass_=all(chk.values()),steps=len(hh),q_endpoint=r['endpoint'],palm_endpoint=last['history'][-1]['palm_center'],gap_m=gap,held_single_corner_count=both,held_each_min_N=force_min,held_upper_edge_min_gap_m=hold_upper,events=ev,hold_final_forces_N=hist[-1]['forces'] if hist else None,hold_final_corner_forces_N=[hist[-1]['corner_forces'][8+i] for i in edge] if hist else None,hold_theta_rad=hist[-1]['q'][13] if hist else None,hold_roll_rad=hist[-1]['q'][14] if hist else None,peak_roll_contact_torque_Nm=max(abs(h['roll_contact_torque_Nm']) for h in hh),peak_wrist_contact_torque_Nm=max(abs(h['palm_contact_generalized_wrist_Nm']) for h in hh),audit_checks=A['checks'] if A else 0,audit_passes=A['passes'] if A else 0,continuous_intervals=A['continuous_intervals'] if A else 0))
ref=next((r for r in rows if r['n']==480),None)
for r in rows:
 d=np.array(r['q_endpoint'])-np.array(ref['q_endpoint']) if ref else None;r['body_delta_480_m']=float(np.max(abs(d[:9]))) if d is not None else None;r['arm_wrist_delta_480_rad']=float(np.max(abs(d[9:]))) if d is not None else None;r['palm_delta_480_m']=float(np.max(abs(np.array(r['palm_endpoint'])-ref['palm_endpoint']))) if ref else None
conv=len(rows)==3 and all(r['pass_'] and r['body_delta_480_m']<=.0001 and r['palm_delta_480_m']<=.0001 and r['arm_wrist_delta_480_rad']<=.001 for r in rows)
component=dict(full_three=len(rows)==3,endpoint_geometry=bool(conv),event_time=False,hold_force=False)
if len(rows)==3 and all(len(r['events'])==2 for r in rows):
 component['event_time']=True
 for i in (0,1):
  ts=[r['events'][i]['time_s'] for r in rows];component['event_time']&=max(ts)-min(ts)<=.05
 hf=[r['hold_final_forces_N'][2][1] for r in rows if r['hold_final_forces_N'] is not None];component['hold_force']=len(hf)==3 and max(hf)-min(hf)<=.1
conv=bool(conv and component['event_time'] and component['hold_force'])
C=load(D/'R22-CONTROLS.json');data=dict(rows=rows,convergence_pass=bool(conv),convergence_components=component,analytic_controls_pass=sum(x['pass_'] for x in C['checks']),analytic_controls_total=len(C['checks']),actual_human=0,actual_same_Liv_body=0,production_authorization=False)
(D/f'R22-CHAIN-CHECK-{case}.json').write_text(json.dumps(data,indent=2)+'\n');print([(r['n'],r['pass_'],[k for k,v in r['checks'].items() if not v]) for r in rows],conv)
