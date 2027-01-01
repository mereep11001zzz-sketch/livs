import json, pathlib, hashlib, math
D=pathlib.Path(__file__).resolve().parent
B=D.parents[1]
R=json.loads((D/'R07-CANDIDATES.json').read_text())
P=json.loads((B/'parallel-r06/representative/R06-CANDIDATES.json').read_text())
S=json.loads((B/'parallel-r06/representative/TRACK-SUMMARY.json').read_text())
checks=[]
def ck(name,ok): checks.append({'check':name,'pass':bool(ok)})
for f in json.loads((D/'SOURCE-LOCK.json').read_text())['files']:
 for base in (B/f['parent'],B/f['parent']/'readback/restored'):
  p=base/f['path'];ck('source-lock '+str(p.relative_to(B)),p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256'])
ck('child seat coverage',len(R['child'])==len({x['seat'] for x in R['child']})==2)
ck('adult seat coverage',set(x['seat'] for x in R['adult'])==set(x['seat'] for x in P['adult']))
for r in R['child']:
 ck(r['seat']+' lift coverage',[x['lift_m'] for x in r['trials']]==[.04,.08,.12])
 for t in r['trials']:
  pre=r['seat']+':'+str(t['lift_m']);ck(pre+' phases',[x['phase'] for x in t['phases']]==['load_shift','lift','advance','lower']);ck(pre+' no actual',t['actual_step_off'] is False)
  ck(pre+' route aggregation',t['continuous_proxy_pass']==all(x['continuous_proxy_pass'] for x in t['phases']))
  ck(pre+' timed aggregation',t['timed_all_pass']==[all(x['timed'][i]['fine']['necessary_pass'] for x in t['phases']) for i in range(3)])
  for p in t['phases']:
   pp=pre+':'+p['phase'];ck(pp+' bounded interval coverage',p['certified_intervals']>0 and p['uncertain_intervals']==0 and p['fail']==[]);ck(pp+' threshold',p['certified_clearance_lower_m']>=-.001 and p['certified_COM_lower_m']>=0);ck(pp+' swept feet and stance',p['foot_sweep_collision']==[] and p['floor_ok'] and p['stance_contact_proxy']);ck(pp+' contact evidence',all(e[0]['platform_contact'] for e in p['endpoint_contacts']))
   for x in p['timed']:
    for m in ['coarse','fine']:
     z=x[m];ck(pp+str(x['duration_s'])+m+' necessary sign',z['necessary_pass']==(z['min_normal_N']>0 and z['min_COP_margin_m']>=0 and z['max_mu']<=.4));ck(pp+str(x['duration_s'])+m+' finite',all(math.isfinite(z[k]) for k in ['min_normal_N','min_COP_margin_m','max_mu']))
    ck(pp+' refinement delta',abs(x['COP_refine_delta_m']-abs(x['coarse']['min_COP_margin_m']-x['fine']['min_COP_margin_m']))<1e-14)
for r in R['adult']:
 prior=next(x for x in P['adult'] if x['seat']==r['seat']);ck(r['seat']+' cases',len(r['cases'])==20)
 for t in r['cases']:
  pre=r['seat']+str(t['T_s'])+'/'+str(t['uncertainty_m']);old=next(x for x in prior['trials'] if x['T_s']==t['T_s']);nom=[x for x in old['cases'] if x['mu']==.4 and x['support_inset_m']==0]
  m=min(x['min_COP_margin_m'] for x in nom)-t['uncertainty_m']-old['refinement_margin_delta_m'];b=prior['prior_space_margin_m']-t['uncertainty_m'];ck(pre+' reference',abs(m-t['worst_COP_m'])<1e-12 and abs(b-t['clearance_budget_remaining_m'])<1e-12);ck(pre+' necessary sign',t['sampled_robust_necessary_pass']==(m>=0 and b>=0 and all(x['necessary_pass'] for x in nom)))
for i,u in enumerate(R['utensil']):
 f=u['mass_kg']*(9.81+u['vertical_acc_m_s2']);sep=u['nominal_sep_m']-u['geometry_uncertainty_m'];off=u['nominal_offset_m']+u['geometry_uncertainty_m'];normal=(f/2+abs(f*off/sep))/u['mu']
 ck(f'utensil {i} independent equilibrium',abs(normal-u['required_normal_each_N'])<1e-12 and u['force_residual']<1e-12 and u['moment_residual']<1e-12);ck(f'utensil {i} threshold and scope',u['below_slips'] and u['above_balances'] and u['actual_grasp'] is False)
ck('utensil full coverage',len(R['utensil'])==len(P['utensil'])*6==648)
ck('no actual body, timing or authorization',R['actual_body_actions']==0 and not R['actual_action_time_measured'] and not R['production_authorization'])
for line in (D/'replay-before.sha256').read_text().splitlines():
 h,name=line.split();ck('byte replay '+name,hashlib.sha256((D/name).read_bytes()).hexdigest()==h)
child=[t for s in R['child'] for t in s['trials']];phase=[p for t in child for p in t['phases']];timed=[v for p in phase for v in p['timed']];adult=[c for s in R['adult'] for c in s['cases']]
summary=dict(scope=R['scope'],actual_body_actions=0,actual_action_time_measured=False,production_authorization=False,body_qualified=False,child_seats=len(R['child']),child_route_candidates=len(child),child_continuous_proxy_pass=sum(t['continuous_proxy_pass'] for t in child),child_certified_intervals=sum(p['certified_intervals'] for p in phase),child_uncertain_intervals=sum(p['uncertain_intervals'] for p in phase),child_timed_necessary_pass_short_medium_long=[sum(t['timed_all_pass'][i] for t in child) for i in range(3)],child_timed_durations_s=[1.5,3.,6.],child_min_certified_clearance_m=min(p['certified_clearance_lower_m'] for p in phase),child_min_certified_COM_margin_m=min(p['certified_COM_lower_m'] for p in phase),child_max_sample_refinement_delta_m=max(v['COP_refine_delta_m'] for v in timed),child_step_off_pass=0,adult_total_seats=len(R['adult']),adult_uncertainty_cases=len(adult),adult_sampled_necessary_pass=sum(c['sampled_robust_necessary_pass'] for c in adult),adult_pass_at_1mm_uncertainty=sum(c['sampled_robust_necessary_pass'] for c in adult if c['uncertainty_m']==.001),utensil_force_sensitivity_cases=len(R['utensil']),utensil_grip_verified=False,utensil_required_normal_each_N_range=[min(u['required_normal_each_N'] for u in R['utensil']),max(u['required_normal_each_N'] for u in R['utensil'])],measured_LIVS_input_count=S['measured_LIVS_input_count'],input_measurements_required=S['input_measurements_required'],physical_breakfast_budget_s=S['physical_breakfast_budget_s'],checks_pass=sum(c['pass'] for c in checks),checks_total=len(checks),replay='OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python run.py; python verify.py')
(D/'TRACK-SUMMARY.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
(D/'verification.json').write_text(json.dumps({'checks':checks,'count':len(checks),'pass':summary['checks_pass']},indent=2,ensure_ascii=False)+'\n');print(summary);assert all(x['pass'] for x in checks)
