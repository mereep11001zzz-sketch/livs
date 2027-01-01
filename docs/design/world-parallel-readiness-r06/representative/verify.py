import json,pathlib,hashlib,math
d=pathlib.Path(__file__).resolve().parent; B=d.parents[1];R=json.loads((d/'R06-CANDIDATES.json').read_text());L=json.loads((d/'SOURCE-LOCK.json').read_text()); M=json.loads((B/'parallel-r05/representative/MEASUREMENT-CONTRACT.json').read_text());checks=[]
def check(name,ok):checks.append({'test':name,'pass':bool(ok)});assert ok,name
for l in L['files']:
 p=B/l['parent']; path=l['path']; check('source:'+path,all(hashlib.sha256(x.read_bytes()).hexdigest()==l['sha256'] and x.stat().st_size==l['bytes'] for x in [p/path,p/'readback/restored'/path]))
for x in R['adult']:
 for t in x['trials']:
  k=x['seat']+str(t['T_s'])
  check(k+':27',len(t['cases'])==27)
  check(k+':convergence',t['refinement_margin_delta_m']<.00001)
  for i,c in enumerate(t['cases']):
   check(k+f':{i}:equilibrium',c['force_moment_residual_Nm']<1e-9)
   check(k+f':{i}:criterion',c['necessary_pass']==(c['min_normal_N']>0 and c['min_COP_margin_m']>=0 and c['max_required_mu']<=c['mu']))
  check(k+':counter',t['robust_pass_count']==sum(c['necessary_pass'] for c in t['cases']))
  check(k+':profile expected',t['robust_pass_count']==(27 if x['seat'].endswith('E') and t['T_s']>=4 else 0))
for x in R['child']:
 for t in x['trials']:
  k=x['seat']+t['route']+str(t['lift_m'])
  check(k+':samples',len(t['samples'])==162)
  for i,s in enumerate(t['samples']):
   check(k+f':{i}:criterion',s['pass_sample']==(s['IK'] and s['clearance_lower_m']>=-.001 and not s['foot_collision'] and s['static_support_margin_m']>=0 and s['floor_ok']))
  check(k+':counter',t['passed_samples']==sum(s['pass_sample'] for s in t['samples']))
  check(k+':control',t['fully_sampled_pass']==(t['route']=='three_phase'))
for i,u in enumerate(R['utensil']):
 check(f'utensil:{i}:force moment',u['translation_residual_N']<1e-12 and u['moment_residual_Nm']<1e-12)
 check(f'utensil:{i}:threshold',u['below_slips'] and u['above_balances'] and not u['actual_grasp'])
check('108 utensil cases',len(R['utensil'])==108)
check('no actual body or authorization',R['actual_body_actions']==0 and not R['actual_action_time_measured'] and not R['production_authorization'])
check('no measurement',M['measured_LIVS_input_count']==0 and len(M['measurements'])==18)
def save(name,record): (d/name).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
save('verification.json',dict(total=len(checks),passed=sum(c['pass'] for c in checks),checks=checks))
save('TRACK-SUMMARY.json',dict(scope=R['scope'],actual_body_actions=0,actual_action_time_measured=False,production_authorization=False,body_qualified=False,adult_total_seats=4,adult_proxy_contact_pass_at_1s=0,adult_proxy_contact_pass_at_4s=2,adult_proxy_contact_pass_at_8s=2,adult_perturbation_cases=540,child_necessary_endpoint_candidates=2,child_static_three_phase_sampled_pass_seats=2,child_step_off_pass=0,utensil_grip_verified=False,utensil_force_sensitivity_cases=108,measured_LIVS_input_count=0,input_measurements_required=18,independent_NHANES_exam_rows=M['nhanes_matching_rows'],physical_breakfast_budget_s=115.625,checks_pass=len(checks),checks_total=len(checks),replay='OPENBLAS_NUM_THREADS=1 python run.py; python verify.py'))
print(len(checks),'checks pass')
