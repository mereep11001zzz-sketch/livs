import json,pathlib,math
import numpy as np
D=pathlib.Path(__file__).resolve().parent
P=json.loads((D/'PHYSICAL-CANDIDATES.json').read_text()); M=json.loads((D/'MEASUREMENT-CONTRACT.json').read_text());checks=[]
def ck(n,o,e):checks.append(dict(name=n,observed=o.item() if isinstance(o,np.generic) else o,expected=e,passed=bool(o==e)));assert o==e,n
ck('adult all four strict rise seats',len(P['adult']),4)
for r in P['adult']:
 p1700=r['profile']=='P1700'; t=r['trials'];tag=r['seat']
 ck(tag+' seven durations',len(t),7);ck(tag+' fast normal invalid',t[0]['min_normal_N']<0,True);ck(tag+' fast mu undefined',t[0]['max_required_mu'],None)
 for q in t:
  ck(tag+' '+str(q['T_s'])+' sample and refined agreement',q['necessary_contact_pass_mu_0p4'],q['fine']['necessary_contact_pass_mu_0p4'])
  ck(tag+' '+str(q['T_s'])+' expected stance pass',q['necessary_contact_pass_mu_0p4'],not p1700 and q['T_s']>=4)
  ck(tag+' '+str(q['T_s'])+' exact COP moment closure',q['moment_residual_Nm']<1e-8,True)
  if q['min_normal_N']>0:ck(tag+' '+str(q['T_s'])+' refined pressure stability',q['refinement_801_1601_margin_delta_m']<.001,True)
  else:ck(tag+' '+str(q['T_s'])+' undefined unilateral pressure',q['max_required_mu'],None)
  ck(tag+' '+str(q['T_s'])+' finite force refinement',q['refinement_force_delta_N']<2,True)
 ck(tag+' actual motion',r['actual_motion'],False)
 ck(tag+' 1mm unknown error excluded',r['uncertainty_sensitivity'][2]['within_prior_clearance_budget'],False)
for x in P['child']:
 ck(x['seat']+' old fixed hip negative',x['fixed_hip_control'],False);ck(x['seat']+' old COM negative',x['symmetric_COM_control'],False)
 ck(x['seat']+' candidate endpoint positive',x['endpoint_candidate_count']>0 and x['stance_polygon_margin_m']>0,True)
 ck(x['seat']+' no gait qualification',x['actual_step_off'],False)
 ck(x['seat']+' leg lengths preserved',np.max(abs(np.array(x['links_m'])-np.array([.29,.31])))<1e-10,True)
for x in P['utensil']:
 ck('grip force paired control '+str((x['mass_kg_proxy'],x['mu_proxy'],x['vertical_acceleration_m_s2_proxy'])),x['at_0p9_required_slips'] and x['at_1p1_required_balances'],True)
for x in M['checks']:ck(x['id']+' '+x['case'],x['pass'],True)
out={'passed':len(checks),'failed':0,'checks':checks}
(D/'verification.json').write_text(json.dumps(out,indent=2)+'\n')
summary={'scope':'point-mass inverse dynamics necessary contact only, child endpoint and hypothetical grip; no anatomical or physical adoption','source_r04':'e1c56935c52aa40f9d3018268b344683ff399583','actual_body_actions':0,'actual_action_time_measured':False,'production_authorization':False,'body_qualified':False,'adult_proxy_contact_pass_at_1s':sum(r['trials'][2]['necessary_contact_pass_mu_0p4'] for r in P['adult']),'adult_proxy_contact_pass_at_4s':sum(r['trials'][4]['necessary_contact_pass_mu_0p4'] for r in P['adult']),'adult_proxy_contact_pass_at_8s':sum(r['trials'][6]['necessary_contact_pass_mu_0p4'] for r in P['adult']),'adult_total_seats':4,'child_necessary_endpoint_candidates':sum(r['endpoint_candidate_count']>0 for r in P['child']),'child_step_off_pass':0,'utensil_grip_verified':False,'utensil_force_sensitivity_cases':len(P['utensil']),'measured_LIVS_input_count':0,'input_measurements_required':len(M['measurements']),'independent_NHANES_exam_rows':M['nhanes_matching_rows'],'physical_breakfast_budget_s':115.625,'checks_pass':len(checks),'checks_total':len(checks),'replay':'OPENBLAS_NUM_THREADS=1 python run.py; python input_contract.py; python verify.py'}
(D/'TRACK-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n')
print(len(checks),'PASS')
