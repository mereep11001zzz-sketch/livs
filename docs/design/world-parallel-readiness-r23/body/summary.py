import pathlib,json,numpy as np,sys
D=pathlib.Path(__file__).parent;case=sys.argv[1] if len(sys.argv)>1 else 'raised';rows=[]
def load(p):return json.load(open(p))
for n in (120,240,480):
 f=D/f'R23-{case}-{n}.json';a=D/f'AUDIT-{case}-{n}.json';l=D/f'LOAD-{case}-{n}.json'
 if not f.exists():continue
 r=load(f);A=load(a) if a.exists() else None;L=load(l) if l.exists() else None;hh=[h for ph in r['phases'] for h in ph['history']];active=[h for h in hh if h['active']];last=r['phases'][-1];ev=r['events'];prior=load(D.parents[1]/'parallel-r22/body'/f'R22-far-{n}.json')
 gap=max(max(abs(h['actual_corner_gaps_m'][i]) for i in h['mode']) for h in active) if active else None
 holds=[]
 for expected in (4,8,10):
  ph=next((p for p in r['phases'] if p['name']==f'hold{expected}'),None)
  if not ph or not ph['history']:continue
  hist=ph['history'];tail=hist[-max(1,int(n*.5/2.4)):];holds.append(dict(expected_N=expected,actual_palm_N=hist[-1]['forces'][2][1],feet_N=[hist[-1]['forces'][i][1] for i in (0,1)],point_xz_max_error_m=max(h['alignment_error_xz_m'] for h in tail),hold_single_count=sum(len(h['active'])==1 for h in hist),theta_rad=hist[-1]['q'][13],roll_rad=hist[-1]['q'][14],world_point_m=hist[-1]['actual_corner_point_m']))
 prefix_ok=True
 if n==480 and case=='raised':
  prefix=load(D/'R23-raised-480-interrupted-prefix.json');prefix_ok=prefix['phases']==r['phases'][:len(prefix['phases'])] and prefix['initial_q']==r['initial_q']
 checks=dict(exact_resume_prefix=prefix_ok,route_complete=r['completed'],hold_pass=r['hold_pass'],terminal_pass=r['terminal_pass'],strict_gap=gap is not None and gap<=1e-10,all_three_plateaus=len(holds)==3 and all(h['hold_single_count']==n and h['point_xz_max_error_m']<=.001 for h in holds),exact_prior=np.array_equal(r['initial_q'],prior['endpoint']) and np.array_equal(r['initial_v'],prior['velocity']),events=len(ev)==2 and ev[0]['phase']=='approach' and ev[0]['type']=='activation' and ev[1]['phase']=='release' and ev[1]['type']=='release',no_reset=all(e['position_reset']==0 for e in ev),audit=bool(A and A['strict_full_pass']),load_audit=bool(L and L['checks']==L['passes'] and len(L['holds'])==3 and all(h['fixture_ground_normal_N'] is not None for h in L['holds'])))
 rows.append(dict(n=n,case=case,checks=checks,pass_=all(checks.values()),steps=len(hh),q_endpoint=r['endpoint'],palm_endpoint=last['history'][-1]['palm_center'] if last['history'] else None,gap_m=gap,events=ev,hold_levels=holds,load_ledger=L['holds'] if L else [],audit_checks=A['checks'] if A else 0,audit_passes=A['passes'] if A else 0,continuous_intervals=A['continuous_intervals'] if A else 0,load_checks=L['checks'] if L else 0,load_passes=L['passes'] if L else 0))
ref=next((r for r in rows if r['n']==480),None)
for r in rows:
 d=np.array(r['q_endpoint'])-np.array(ref['q_endpoint']) if ref else None;r['body_delta_480_m']=float(np.max(abs(d[:9]))) if d is not None else None;r['arm_wrist_delta_480_rad']=float(np.max(abs(d[9:]))) if d is not None else None;r['palm_delta_480_m']=float(np.max(abs(np.array(r['palm_endpoint'])-ref['palm_endpoint']))) if ref else None
conv=len(rows)==3 and all(r['pass_'] and r['body_delta_480_m']<=.0001 and r['palm_delta_480_m']<=.0001 and r['arm_wrist_delta_480_rad']<=.001 for r in rows)
component=dict(full_three=len(rows)==3,endpoint_geometry=bool(conv),event_time=False,hold_force=False)
if len(rows)==3 and all(len(r['events'])==2 for r in rows):
 component['event_time']=True
 for i in (0,1):
  ts=[r['events'][i]['time_s'] for r in rows];component['event_time']&=max(ts)-min(ts)<=.05
 component['hold_force']=all(len(r['hold_levels'])==3 for r in rows)
 if component['hold_force']:
  for j in range(3):
   fs=[r['hold_levels'][j]['actual_palm_N'] for r in rows];component['hold_force']&=max(fs)-min(fs)<=.1
conv=bool(conv and component['event_time'] and component['hold_force'])
C=load(D/'R23-CONTROLS.json');data=dict(rows=rows,convergence_pass=conv,convergence_components=component,analytic_controls_pass=sum(x['pass_'] for x in C['checks']),analytic_controls_total=len(C['checks']),actual_human=0,actual_same_Liv_body=0,production_authorization=False)
(D/f'R23-CHAIN-CHECK-{case}.json').write_text(json.dumps(data,indent=2)+'\n');print([(r['n'],r['pass_'],[k for k,v in r['checks'].items() if not v]) for r in rows],conv)
