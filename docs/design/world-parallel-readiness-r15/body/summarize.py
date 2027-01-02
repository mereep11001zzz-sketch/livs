import pathlib,json,hashlib,numpy as np
D=pathlib.Path(__file__).parent
runs=[];checks=0;passes=0;geo=0
for f in sorted(D.glob('R15-*.json')):
 if f.name in ('R15-CONTROLS.json','R15-CHAIN-CHECK.json'):continue
 r=json.loads(f.read_text());last=r['phases'][-1];n=r['steps'];case=r['case'];audit=D/f'AUDIT-{case}-{n}.json';a=json.loads(audit.read_text()) if audit.exists() else None
 if a:checks+=a['checks'];passes+=a['passes'];geo+=sum(p['certified_subintervals'] for p in a['geometry']['phases'])
 run=dict(file=f.name,case=case,steps=n,completed=r['completed'],terminal=r['terminal_hold_pass'],accepted_steps=sum(p['accepted_steps'] for p in r['phases']),geometry_pass=a['geometry']['pass_'] if a else None,checks=a['checks'] if a else None,passes=a['passes'] if a else None,last_speed_m_s=float(np.max(abs(np.array(r['velocity'])))),events=r['events'],phases=[dict(name=p['name'],completed=p['completed'],active_samples=p['active_samples'],accepted_steps=p['accepted_steps'],endpoint=p['endpoint'],velocity=p['velocity'],normal_force_N=p['history'][-1]['normal_force_N'] if p['history'] else None,max_correction_N=p['max_correction_N'],failure=p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']]);runs.append(run)
c=json.load(open(D/'R15-CONTROLS.json'));checks+=len(c);passes+=sum(x['pass_'] for x in c)
S=dict(scope='R14 exact continuation, near-floor recontact and load redistribution; only reduced 7-link numerical fixture',actual_body_actions=0,body_qualified=False,production_authorization=False,actual_action_time_measured=False,measured_LIVS_input_count=0,input_measurements_required=18,adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,checks_total=checks,checks_pass=passes,continuous_geometry_intervals=geo,runs=runs)
(D/'TRACK-SUMMARY.json').write_text(json.dumps(S,indent=2)+'\n')
print('checks',passes,checks,'geo',geo,'runs',len(runs),'steps',sum(r['accepted_steps'] for r in runs))
for r in runs:print(r['case'],r['steps'],r['accepted_steps'],r['terminal'],r['phases'][-1]['failure'],r['geometry_pass'])
