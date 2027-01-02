import pathlib,json,numpy as np
D=pathlib.Path(__file__).parent;C=json.load(open(D/'R18-CHAIN-CHECK.json'));co=json.load(open(D/'R18-CONTROLS.json'));checks=len(co['checks']);passes=sum(r['pass_'] for r in co['checks']);geo=0;audits=[];coupling=[];runs=[]
for f in D.glob('AUDIT-*.json'):
 a=json.load(open(f));checks+=a['checks'];passes+=a['passes'];geo+=a['continuous_geometry_intervals'];audits.append(dict(file=f.name,checks=a['checks'],passes=a['passes'],geometry=a['continuous_geometry_pass'],strict_pass=a['strict_full_pass']))
for f in D.glob('COUPLING-*.json'):
 a=json.load(open(f));checks+=a['checks'];passes+=a['passes'];coupling.append({k:v for k,v in a.items() if k!='rows'})
for f in sorted(D.glob('R18-*.json')):
 if f.name in ('R18-CONTROLS.json','R18-CHAIN-CHECK.json'):continue
 r=json.load(open(f));runs.append(dict(n=r['n'],case=r['case'],completed=r['completed'],hold_pass=r['hold_pass'],terminal_pass=r['terminal_pass'],accepted_steps=sum(p['accepted_steps'] for p in r['phases']),events=r['events'],phases=[dict(name=p['name'],completed=p['completed'],active_samples=p['active_samples'],accepted_steps=p['accepted_steps'],failure=p['first_fail']['reason'] if p['first_fail'] else None) for p in r['phases']]))
rep=D/'replay.log';S=dict(scope='R17 exact leg state; hypothetical 13-link 13DOF massful arms/palm coupled three-contact model',actual_body_actions=0,actual_same_Liv_physical_contact=0,body_qualified=False,production_authorization=False,measured_LIVS_input_count=0,input_measurements_required=18,adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,checks_total=checks,checks_pass=passes,continuous_geometry_intervals=geo,accepted_step_total_all_candidates=sum(r['accepted_steps'] for r in runs),runs=runs,chain=C,audits=audits,coupling=coupling,mass_metrics=co['metrics'],replay120_exact=rep.exists() and all(f'R18-{c}-120.json: OK' in rep.read_text() for c in ('strict','direct')))
(D/'TRACK-SUMMARY.json').write_text(json.dumps(S,indent=2)+'\n');print('runs',len(runs),'accepted',S['accepted_step_total_all_candidates'],'checks',passes,checks,'geo',geo,'convergence',C['convergence_pass'])
