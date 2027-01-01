import pathlib,json,hashlib,numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];R=json.load(open(D/'R11-CANDIDATES.json'));H=json.load(open(D/'R11-RIGID.json'));S=json.load(open(D/'R11-STIFFER.json'));C=json.load(open(D/'R11-COUPLED-CORNER.json'));F=json.load(open(D/'R11-DISSIPATIVE.json'));lock=json.load(open(D/'SOURCE-LOCK.json'));checks=[]
def ck(n,x):checks.append(dict(name=n,pass_=bool(x)))
for x in lock['r10_files']+lock['ancestor_r09']+lock['ancestors']:
 p=B/x['path'];ck('source '+x['path'],p.stat().st_size==x['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'])
old=json.load(open(B/'parallel-r10/representative/TRACK-SUMMARY.json'));ck('prior failures preserved',R['prior_r10_strict_accepted']==[n-1 for n in old['strict_contact_samples']]==[38,75] and R['prior_r10_full_extension_pass']==old['strict_completed']==0 and R['prior_r09_baseline_failed']==18 and R['prior_r09_additional_failed']==7 and R['prior_r08_failed']==1050)
ck('not product',R['actual_body_actions']==0 and not R['actual_action_time_measured'] and not R['production_authorization'])
for group,data,k in [('compliance',R,1e8),('rigid',H,None),('stiffer',S,1e9)]:
 for a in data['controls']:
  ck(group+a['name'],a['pass_']);
  if a['name']=='static_two':
   # independent diagonal mass 2kg, gravity velocity -0.0981, dt .01; analytic normal impulse.
   p=.1962 if k is None else ((k*.01**2+25000*.01)*.0981)/(1+.5*(k*.01**2+25000*.01));ck(group+' diagonal analytic impulse',abs(a['impulse_Ns'][1]-p)<1e-10 and abs(a['impulse_Ns'][4]-p)<1e-10)
for group,data in [('compliance',R),('rigid',H),('stiffer',S),('coupled',C),('dissipative',F)]:
 for r in data['results']:
  pre=group+str((r['steps'],r['redistribute']));ck(pre+' completion',r['completed']==(len(r['phases'])==3 and all(p['completed'] for p in r['phases'])));ck(pre+' events no clipping',all(e['position_reset_m']==0 for e in r['events']));
  for p in r['phases']:
   ck(pre+p['name']+' accepted samples count',len(p['normal_force_history_N'][0])==len(p['normal_force_history_N'][1])==p['accepted_steps']);ck(pre+p['name']+' relative actuator no net force',p['max_actuator_net_force_N']<1e-10)
   for s in p['samples']:
    X=np.array(s['corner_forces_N']);P=np.array(s['corner_points']);Ftot=np.array(s['force_N']);N=np.array(s['moment_Nm']);Ffoot=np.array(s['foot_forces_N']);ck(pre+p['name']+' independent 6-axis and per-foot',np.max(np.abs(X.sum((0,1))-Ftot))<1e-5 and np.max(np.abs(np.cross(P,X).sum((0,1))-N))<1e-5 and np.max(np.abs(X.sum(1)-Ffoot))<1e-5);ck(pre+p['name']+' unilateral friction',np.min(X[:,:,1])>=-1e-8 and np.max(np.abs(X[:,:,0])+np.abs(X[:,:,2])-.4*X[:,:,1])<=1e-6);ck(pre+p['name']+' geometry',min(s['gaps_m'])>=-1e-6 and all(g['ok'] and g['clearance_m']>=-.001 and g['floor_min_m']>=-1e-6 and g['foot_collision']==[] for g in s['geometry']));ck(pre+p['name']+' no precontact and tangential work',not s['diagnostics']['positive_gap_force'] and s['diagnostics']['max_tangent_work_J']<=1e-8)
# Explicitly preserve observed unsuccessful physical cases as negative inspections (not artifact/arithmetical errors).
for r in R['results']:ck('original compliance floor tolerance '+str((r['steps'],r['redistribute'])),r['phases'][0]['max_penetration_m']<=1e-6)
for r in C['results']:ck('coupled tangent work threshold '+str(r['steps']),r['phases'][-1]['first_fail']['diagnostics']['max_tangent_work_J']<=1e-8)
for f in ['replay-before.sha256','dissipative-before.sha256']:
 if (D/f).exists():
  for line in (D/f).read_text().splitlines():
   h,n=line.split();ck('replay '+n,hashlib.sha256((D/n).read_bytes()).hexdigest()==h)
summary=dict(scope=R['scope'],actual_body_actions=0,body_qualified=False,production_authorization=False,actual_action_time_measured=False,measured_LIVS_input_count=0,input_measurements_required=18,articulated_rigid_body_segments=7,free_translation_coordinates=9,prior_r10_strict_accepted=[38,75],prior_r10_full_extension_pass=0,prior_r09_baseline_failed=18,prior_r09_additional_failed=7,prior_r08_failed=1050,adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,checks_pass=sum(x['pass_'] for x in checks),checks_total=len(checks))
for group,data in [('compliance',R),('rigid',H),('stiffer',S),('coupled',C),('dissipative',F)]:
 summary[group+'_runs']=[dict(steps=r['steps'],redistribute=r['redistribute'],completed=r['completed'],accepted_steps=sum(p['accepted_steps'] for p in r['phases']),new_foot_active_samples=sum(p['active_samples'][0] for p in r['phases']),old_foot_active_samples=sum(p['active_samples'][1] for p in r['phases']),max_penetration_m=max(p['max_penetration_m'] for p in r['phases']),events=r['events']) for r in data['results']]
(D/'TRACK-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');(D/'verification.json').write_text(json.dumps(checks,indent=2)+'\n');print('checks',summary['checks_pass'],summary['checks_total']);assert all(x['pass_'] for x in checks)
