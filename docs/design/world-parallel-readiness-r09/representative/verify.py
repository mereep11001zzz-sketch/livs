import pathlib,json,hashlib,numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];R=json.loads((D/'R09-CANDIDATES.json').read_text());prior=json.loads((B/'parallel-r08/representative/R08-CANDIDATES.json').read_text());P=json.loads((B/'parallel-r08/representative/TRACK-SUMMARY.json').read_text());checks=[]
def ck(name,b):checks.append(dict(name=name,pass_=bool(b)))
for x in json.loads((D/'SOURCE-LOCK.json').read_text())['files']:
 f=B/x['path'];ck(x['path'],f.stat().st_size==x['bytes'] and hashlib.sha256(f.read_bytes()).hexdigest()==x['sha256'])
ck('prior 1050 failures retained',R['prior_infeasible_contact_samples']==P['infeasible_contact_samples']==sum(p[k]['failed_contact_samples'] for s in prior['results'] for tr in s['trials'] for t in tr['timed'] for p in t['phases'] for k in ['coarse','fine'])==1050)
for c in R['controls']:ck(c['name'],c['pass_'])
ck('full route matrix',set((x['lift_m'],x['total_candidate_s'],x['steps_per_phase']) for x in R['results'])==set((h,T,n) for h in [.04,.08,.12] for T in [1.5,3.,6.] for n in [12,24]))
ck('no body approval',R['actual_body_actions']==0 and not R['actual_action_time_measured'] and not R['production_authorization'])
for r in R['results']+R['negative_routes']:
 pre=str((r['lift_m'],r['total_candidate_s'],r['steps_per_phase'],r['mode']));ck(pre+' completion',r['completed']==(len(r['phases'])==4 and all(p['completed'] for p in r['phases'])));ck(pre+' time',abs(r['integrated_time_s']-sum(p['duration_s']*p['steps_executed']/p['steps'] for p in r['phases']))<1e-12)
 for p in r['phases']:
  ck(pre+p['name']+' completion',p['completed']==(p['first_fail'] is None and p['steps_executed']==p['steps']));ck(pre+p['name']+' inertia',p['min_mass_eigenvalue']>0);ck(pre+p['name']+' equation and energy',p['max_forward_equation_residual']<1e-7 and p['max_kinetic_energy_identity_error_J']<1e-7)
  for s in p['samples']:
   f=np.array(s['contact_forces']);pts=np.array(s['contact_points']);ck(pre+p['name']+' independent contact residual',np.max(np.abs(f.sum(0)-s['force']))<1e-5 and np.max(np.abs(np.cross(pts,f).sum(0)-s['moment']))<1e-5);ck(pre+p['name']+' independent friction and normal',np.min(f[:,1])>=-1e-8 and np.max(np.abs(f[:,0])+np.abs(f[:,2])-.4*f[:,1])<=1e-6);ck(pre+p['name']+' geometry both seats',len(s['geometry'])==2 and all(g['lower_clearance_m']>=-.001 and g['floor_min_m']>=-1e-6 and g['foot_collision']==[] and g['ok'] for g in s['geometry']))
# verify replay hash if present
f=D/'replay-before.sha256'
if f.exists():
 for line in f.read_text().splitlines():
  h,n=line.split();ck('replay '+n,hashlib.sha256((D/n).read_bytes()).hexdigest()==h)
rows=R['results'];refined=[r for r in rows if r['steps_per_phase']==24];coarse=[r for r in rows if r['steps_per_phase']==12];phase=[p for r in rows for p in r['phases']];summary=dict(scope=R['model'],actual_body_actions=0,body_qualified=False,production_authorization=False,actual_action_time_measured=False,measured_LIVS_input_count=0,input_measurements_required=18,articulated_rigid_body_segments=7,forward_route_physical_path_candidates=9,fixture_seats=2,forward_runs=18,prior_infeasible_contact_samples=1050,forward_completed_coarse=[sum(x['completed'] for x in coarse if x['total_candidate_s']==t) for t in [1.5,3.,6.]],forward_completed_fine=[sum(x['completed'] for x in refined if x['total_candidate_s']==t) for t in [1.5,3.,6.]],integrated_steps=sum(p['steps_executed'] for p in phase),max_forward_equation_residual=max(p['max_forward_equation_residual'] for p in phase),max_energy_identity_error_J=max(p['max_kinetic_energy_identity_error_J'] for p in phase),min_mass_eigenvalue=min(p['min_mass_eigenvalue'] for p in phase),max_tracking_error_m_coarse=max(p['max_position_error_m'] for r in coarse for p in r['phases']),max_tracking_error_m_fine=max(p['max_position_error_m'] for r in refined for p in r['phases']),adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,checks_pass=sum(x['pass_'] for x in checks),checks_total=len(checks))
(D/'TRACK-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');(D/'verification.json').write_text(json.dumps(checks,indent=2)+'\n');print(summary);assert all(x['pass_'] for x in checks)
