import pathlib,json,numpy as np
D=pathlib.Path(__file__).parent;C=json.load(open(D/'R17-CHAIN-CHECK.json'));rows=C['results'];checks=passes=geo=accepted=0;joints=[];audits=[]
for f in D.glob('AUDIT-*.json'):
 a=json.load(open(f));checks+=a['checks'];passes+=a['passes'];geo+=sum(p['certified_subintervals'] for p in a['geometry']['phases']);audits.append(dict(file=f.name,checks=a['checks'],passes=a['passes'],geom=a['geometry']['pass_']))
for f in D.glob('JOINT-*.json'):
 a=json.load(open(f));checks+=a['checks'];passes+=a['passes'];peak=max((j['moment_norm_Nm'],p['phase'],p['k'],j['foot'],j['joint']) for p in a['records'] for j in p['joints']);joints.append(dict(file=f.name,samples=a['samples'],checks=a['checks'],passes=a['passes'],peak=peak,per_joint_Nm=a['sampled_max_joint_moment_Nm']))
for f in D.glob('R17-*.json'):
 if f.name in ('R17-CONTROLS.json','R17-CHAIN-CHECK.json'):continue
 r=json.load(open(f));accepted+=sum(p['accepted_steps'] for p in r['phases'])
c=json.load(open(D/'R17-CONTROLS.json'));checks+=len(c);passes+=sum(x['pass_'] for x in c)
replay=D/'replay-selected120.log';negative=D/'replay-negative120.log';S=dict(scope='exact R16 continuation, shortened reciprocal two-step sequence and sampled lower-limb moment demand',actual_body_actions=0,actual_same_Liv_physical_contact=0,body_qualified=False,production_authorization=False,actual_action_time_measured=False,measured_LIVS_input_count=0,input_measurements_required=18,adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,checks_total=checks,checks_pass=passes,continuous_geometry_intervals=geo,accepted_step_total_all_candidates=accepted,runs=rows,chain=C,joint_audits=joints,geometry_force_audits=audits,replay_selected120_exact=replay.exists() and all(f'R17-optimized-fast-0.25-{m}-120.json: OK' in replay.read_text() for m in ('old','new')),replay_negative120_exact=negative.exists() and 'R17-uniform-0.25-old-120.json: OK' in negative.read_text())
(D/'TRACK-SUMMARY.json').write_text(json.dumps(S,indent=2)+'\n');print('runs',len(rows),'accepted',accepted,'checks',passes,checks,'geom',geo,'chain',C['two_step_convergence'],'joints',sum(x['samples'] for x in joints),sum(x['checks'] for x in joints))
