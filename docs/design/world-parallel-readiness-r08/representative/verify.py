import json,pathlib,hashlib,math, numpy as np
D=pathlib.Path(__file__).resolve().parent;B=D.parents[1];R=json.loads((D/'R08-CANDIDATES.json').read_text());R7=json.loads((B/'parallel-r07/representative/R07-CANDIDATES.json').read_text());checks=[]
def ck(name,x):checks.append({'name':name,'pass':bool(x)})
for x in json.loads((D/'SOURCE-LOCK.json').read_text())['files']:
 p=B/x['path'];ck('source '+x['path'],p.stat().st_size==x['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'])
for c in R['controls']:ck(c['name'],c['pass_'])
ck('two seats',set(x['seat'] for x in R['results'])==set(x['seat'] for x in R7['child']))
counts=[0,0,0];oldcounts=[0,0,0];samples=fail=0;eq=fr=0;deltas=[];peak=0
for s in R['results']:
 old=next(x for x in R7['child'] if x['seat']==s['seat']);ck(s['seat']+' lifts',[x['lift_m'] for x in s['trials']]==[x['lift_m'] for x in old['trials']]);
 for tr,o in zip(s['trials'],old['trials']):
  for i,t in enumerate(tr['timed']):
   counts[i]+=t['all_samples_feasible'];oldcounts[i]+=o['timed_all_pass'][i];p=s['seat']+str(tr['lift_m'])+'/'+str(t['total_s']);ck(p+' route',t['all_samples_feasible']==all(x['fine']['all_contact_samples_feasible'] for x in t['phases']));ck(p+' duration',abs(sum(x['duration_s'] for x in t['phases'])-t['total_s'])<1e-12)
   for x in t['phases']:
    for k in ['coarse','fine']:
     v=x[k];ck(p+x['name']+k+' arithmetic',v['all_contact_samples_feasible']==(v['failed_contact_samples']==0) and v['samples']==(81 if k=='coarse' else 161));ck(p+x['name']+k+' residual',v['max_balance_residual']<1e-5 and v['max_friction_violation_N']<1e-6);samples+=v['samples'];fail+=v['failed_contact_samples'];eq=max(eq,v['max_balance_residual']);fr=max(fr,v['max_friction_violation_N']);peak=max(peak,v['max_joint_wrench_Nm'])
     for z in v['example_wrenches']:
      f=np.array(z['forces_N']);P=np.array(z['contact_points']);F=np.array(z['required_force_N']);T=np.array(z['required_moment_Nm']);ck(p+x['name']+k+' independent force/moment',np.max(np.abs(f.sum(0)-F))<1e-5 and np.max(np.abs(np.cross(P,f).sum(0)-T))<1e-5);ck(p+x['name']+k+' independent unilateral cone',np.min(f[:,1])>=-1e-8 and np.max(np.abs(f[:,0])+np.abs(f[:,2])-.4*f[:,1])<=1e-6)
    deltas.append(abs(x['coarse']['min_COP_bbox_margin_m']-x['fine']['min_COP_bbox_margin_m']))
ck('retained actual limits',R['actual_body_actions']==0 and R['adult_1mm_prior_pass']==0 and not R['utensil_grip_verified'] and not R['production_authorization'])
if (D/'replay-before.sha256').exists():
 for line in (D/'replay-before.sha256').read_text().splitlines():
  h,n=line.split();ck('replay '+n,hashlib.sha256((D/n).read_bytes()).hexdigest()==h)
summary=dict(actual_body_actions=0,body_qualified=False,production_authorization=False,actual_action_time_measured=False,measured_LIVS_input_count=0,input_measurements_required=18,articulated_rigid_body_segments=7,child_route_candidates=6,child_contact_feasible_short_medium_long=counts,prior_point_mass_pass_short_medium_long=oldcounts,child_timed_durations_s=[1.5,3,6],inverse_dynamic_contact_sample_count=samples,infeasible_contact_samples=fail,maximum_force_moment_residual=eq,maximum_friction_violation_N=fr,max_COP_sample_refinement_delta_m=max(deltas),max_joint_wrench_Nm=peak,adult_pass_at_1mm_uncertainty=0,utensil_grip_verified=False,checks_pass=sum(x['pass'] for x in checks),checks_total=len(checks))
(D/'TRACK-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');(D/'verification.json').write_text(json.dumps(checks,indent=2)+'\n');print(summary);assert all(x['pass'] for x in checks)
