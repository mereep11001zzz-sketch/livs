import pathlib,json,hashlib,numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];R=json.load(open(D/'R10-CANDIDATES.json'));F=json.load(open(D/'R10-COUPLED-IMPACT.json'));C=json.load(open(D/'R10-COMPLIANT.json'));S=json.load(open(D/'SOURCE-LOCK.json'));H=json.load(open(D/'R10-STRICT-COMPLIANCE.json'));checks=[]
def ck(n,x):checks.append(dict(name=n,pass_=bool(x)))
for f in S['r09_files']+S['ancestor_files']:
 p=B/f['path'];ck('source '+f['path'],p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'])
prior=json.load(open(B/'parallel-r09/representative/TRACK-SUMMARY.json'));ck('prior failures retained',R['prior_R09_failed_base_runs']==prior['forward_runs']==18 and R['prior_R09_additional_failed']==prior['additional_runs']-prior['additional_completed']==7 and R['prior_R08_failed_samples']==1050)
for c in R['controls']:ck(c['name'],c['pass_'])
for c in C['controls']:ck('implicit compliance law',c['pass_'])
ck('no product approval',R['actual_body_actions']==0 and not R['actual_action_time_measured'] and not R['production_authorization'])
def stance(s):
 f=np.array(s['stance_forces_N']);P=np.array(s['stance_points']);F=np.array(s['total_force_N'])-s['floor_force_N'];N=np.array(s['total_moment_Nm'])-s['floor_moment_Nm'];return np.max(np.abs(f.sum(0)-F))<1e-5 and np.max(np.abs(np.cross(P,f).sum(0)-N))<1e-5 and np.min(f[:,1])>=-1e-8 and np.max(np.abs(f[:,0])+np.abs(f[:,2])-.4*f[:,1])<=1e-6
for group,runs in [('hard',R['results']),('coupled',F),('compliant-baseline',[C['baseline']])]:
 for r in runs:
  pre=group+str((r['lift_m'],r['duration_s'],r['steps']));ck(pre+' original completion',r['completed_original']==(len(r['phases'])>=4 and all(p['completed'] for p in r['phases'][:4])));ck(pre+' full completion',r['completed_all']==(len(r['phases'])==(7 if r['extension'] else 4) and all(p['completed'] for p in r['phases'])))
  for p in r['phases']:
   ck(pre+p['name']+' forward equation',p['max_forward_equation_residual']<1e-7)
   for s in p['accepted_sample_evidence']:
    ck(pre+p['name']+' stance balance',stance(s));ck(pre+p['name']+' geometry',all(g['ok'] and g['clearance_m']>=-.001 and g['floor_min_m']>=-1e-6 and g['foot_collision']==[] for g in s['geometry']));ck(pre+p['name']+' unilateral',s['normal_force_N']>=0 and (not s['active'] or abs(s['gap_m'])<=1e-6))
   for e in p['events']:
    if e['type']=='impact':ck(pre+p['name']+' event root',0<=e['gap_m']<1e-8 and e['root_bracket_s']<1e-8 and e['pre_velocity_m_s']<0 and e['position_reset_m']==0);ck(pre+p['name']+' rejected impact scope',e['stance_impulse_feasible']==False if p['first_fail'] and 'INFEASIBLE' in p['first_fail']['reason'] else True)
for r in C['results']:
 pre='compliance '+str(r['steps']);ck(pre+' completion',r['completed']==(len(r['phases'])==3 and all(p['completed'] for p in r['phases'])));
 for e in r['events']:ck(pre+' no clipping and positive normal',e['position_reset_m']==0 and e['normal_N']>=0)
 for p in r['phases']:
  ck(pre+p['name']+' law',p['max_law_residual_N']<=1e-6)
  for s in p['samples']:ck(pre+p['name']+' stance',stance(s));ck(pre+p['name']+' geometry',all(g['ok'] and g['clearance_m']>=-.001 and g['floor_min_m']>=-1e-6 and g['foot_collision']==[] for g in s['geometry']));ck(pre+p['name']+' normal law',s['normal_N']>=0 and abs(s['normal_N']-max(0,-1e8*s['gap_m']-25000*s['v_normal_m_s']))<=1e-6)
# Earlier spring/damper variant can apply force on a separated interval; retain this negative check.
for r in C['results']:
 for e in r['events']:
  if e['type']=='normal_activation':ck('unlimited penalty separation '+str(r['steps']),e['gap_m']<=1e-12 or e['normal_N']<=1e-9)
for r in H['results']:
 pre='strict '+str(r['steps']);ck(pre+' completion',r['completed']==(len(r['phases'])==3 and all(p['completed'] for p in r['phases'])))
 for e in r['events']:ck(pre+' contact separation and no reset',e['position_reset_m']==0 and e['normal_N']>=0 and (e['gap_m']<=1e-12 or e['normal_N']<=1e-9))
 for p in r['phases']:
  ck(pre+p['name']+' law',p['max_law_residual_N']<=1e-6)
  for x in p['samples']:
   ck(pre+p['name']+' stance',stance(x));ck(pre+p['name']+' geometry',all(g['ok'] and g['clearance_m']>=-.001 and g['floor_min_m']>=-1e-6 and g['foot_collision']==[] for g in x['geometry']));ck(pre+p['name']+' separation',x['normal_N']>=0 and (x['gap_m']<=1e-12 or x['normal_N']<=1e-9));ck(pre+p['name']+' negative gap law',x['gap_m']>=-1e-12 or abs(x['normal_N']-max(0,-1e8*x['gap_m']-25000*x['v_normal_m_s']))<=1e-6)
for c in H['controls']:ck('strict implicit law',c['pass_'])
for file in ['replay-before.sha256','coupled-before.sha256','compliant-before.sha256','strict-before.sha256']:
 p=D/file
 if p.exists():
  for line in p.read_text().splitlines():
   h,n=line.split();ck('replay '+n,hashlib.sha256((D/n).read_bytes()).hexdigest()==h)
summary=dict(scope=R['scope'],actual_body_actions=0,body_qualified=False,production_authorization=False,actual_action_time_measured=False,measured_LIVS_input_count=0,input_measurements_required=18,articulated_rigid_body_segments=7,prior_R09_failed_base_runs=18,prior_R09_additional_failed=7,prior_R08_failed_samples=1050,hard_original_completed=sum(r['completed_original'] for r in R['results']),hard_total_runs=len(R['results']),hard_contact_events=sum(e['type']=='impact' for r in R['results'] for p in r['phases'] for e in p['events']),hard_impact_accepted=sum(e.get('stance_impulse_feasible',False) for r in R['results'] for p in r['phases'] for e in p['events'] if e['type']=='impact'),coupled_total_runs=len(F),coupled_completed=sum(r['completed_all'] for r in F),compliant_runs=len(C['results']),compliant_completed=sum(r['completed'] for r in C['results']),compliant_activations=sum(e['type']=='normal_activation' for r in C['results'] for e in r['events']),compliant_releases=sum(e['type']=='normal_release' for r in C['results'] for e in r['events']),compliant_max_penetration_m=max(p['max_penetration_m'] for r in C['results'] for p in r['phases']),compliant_max_normal_N=max(p['max_normal_N'] for r in C['results'] for p in r['phases']),strict_runs=len(H['results']),strict_completed=sum(r['completed'] for r in H['results']),strict_activations=sum(e['type']=='normal_activation' for r in H['results'] for e in r['events']),strict_releases=sum(e['type']=='normal_release' for r in H['results'] for e in r['events']),strict_contact_samples=[sum(p['active_samples'] for p in r['phases']) for r in H['results']],strict_max_penetration_m=max(p['max_penetration_m'] for r in H['results'] for p in r['phases']),adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,checks_pass=sum(x['pass_'] for x in checks),checks_total=len(checks))
(D/'TRACK-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');(D/'verification.json').write_text(json.dumps(checks,indent=2)+'\n');print(summary);assert all(x['pass_'] for x in checks)
