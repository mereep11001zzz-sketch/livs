import json,pathlib,math,hashlib,numpy as np
import continuous as C
D=pathlib.Path(__file__).parent;load=lambda p:json.loads((D/p).read_text());checks=[]
def ck(n,v):
 checks.append({'name':n,'passed':bool(v)});assert v,n
a=load('strict-search-results.json')['rows'];b=load('strict-refined-results.json')['rows'];q=load('continuous-results.json')['rows'];init=load('continuous-initial-depth10.json')['rows'];u=load('manipulation-results.json')['rows'];ch=load('child-step-results.json')['rows'];anth=load('ANTHROPOMETRY-RESULTS.json')
ck('old strict sampled pass 2',sum(x['result']['status']=='SAMPLED_PROXY_PASS' for x in a)==2)
ck('refined strict sampled passes 4',sum(x['result']['status']=='SAMPLED_PROXY_PASS' for x in b)==4)
ck('six same identities',len(q)==6 and [r['seat'] for r in q]==[r['seat'] for r in b]==[r['seat'] for r in a]==[r['seat'] for r in u])
count=0;unc=0;mins=[]
for old,new,res,initial in zip(a,b,q,init):
 x,y=res['results'];ck('R03 continuous strict fail '+res['seat'],x['status']=='SPATIAL_STRICT_FAIL' and x['min_lower_m']<-.001)
 if res['profile']=='C10-hypothetical':ck('child path candidate no '+res['seat'],y['status']=='NO_CANDIDATE');continue
 ck('strict spatial '+res['seat'],y['status']=='SPATIAL_STRICT_PASS' and y['min_lower_m']>=-.001)
 ck('strict temporal '+res['seat'],y['time']['status']=='CONTINUOUS_PROXY_PASS' and y['time']['min_certified_lower_m']>=-.001 and y['time']['uncertain_count']==0)
 ck('finite candidate '+res['seat'],y['time']['certified_intervals']>0 and y['time']['evaluations']>0)
 mins.append(y['time']['min_certified_lower_m']);count+=1
 unc+=initial['results'][1]['time']['status']=='UNRESOLVED_BOUND'
 for n in ['seated_reposition_samples','prelean_samples']:
  ck(n+' '+res['seat'],len(new['result'][n])==81 and all(z['status']=='PASS' for z in new['result'][n]))
 for z in new['result']['controls']:ck('matched '+res['seat']+' '+z['name'],z['pass'])
ck('depth10 unresolved retained',unc==2)
for r in ch:
 ck('child step off no '+r['seat'],r['actual_step_off'] is False and not r['fixed_hip_target_IK'] and not r['single_foot_statically_supported'])
 ck('child lateral bound '+r['seat'],abs(r['min_lateral_COM_shift_m']-.0325)<1e-12)
for r in u:
 if r['profile']=='P1800':
  ck('utensil sequence '+r['seat'],r['status']=='SAMPLED_LIFT_STAGE_PROXY_PASS' and r['body_1mm_pass'] and len(r['samples'])==61)
  ck('utensil blocker '+r['seat'],r['negative_spoon_block_detected'])
 else:ck('old no arm '+r['seat'],r['status']=='NO_R03_ARM_POSE')
# Matched spatial collision control: endpoints clear but continuous segment crosses box.
st={'segments':[('fixture',np.array([[-1.,0,0],[1.,0,0]]),np.array([.01,.01]))],'feet':[]}
box=[('box',np.array([-.001,-.02,-.02]),np.array([.001,.02,.02]))]
l,h,_,_=C.exact_space(st,box);ck('continuous midpoint negative',h<-.009)
l2,h2,_,_=C.exact_space(st,[('box',box[0][1]+[0,.2,0],box[0][2]+[0,.2,0])]);ck('continuous matched clear',l2>.16)
ck('NHANES sample exact join',anth['body_rows']==anth['matched_body_rows']==8860 and anth['demographic_rows']==11933)
ck('no LIVS measured inputs',anth['measured_LIVS_input_count']==0)
for r in load('NHANES-SOURCE-LOCK.json'):
 p=D/r['path'];ck('source '+r['path'],p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'])
out={'scope':'Numerical proxy artifact checks; not dynamic or anthropometric acceptance','checks':checks,'passed':len(checks),'failed':0}
(D/'verification.json').write_text(json.dumps(out,indent=2)+'\n')
summary={'scope':'sampled and bounded continuous geometry only; source anthropometry independent but no actual LIVS subject measurement','source_r03':'49462b3b0d53b7d8e3557f9bba3500f7ed4544cf','unchanged_fixture_strict_sampled_pass':4,'strict_continuous_rise_pass':count,'total_seats':6,'min_certified_lower_m':min(mins),'child_shift25_strict_pass':0,'child_step_off_pass':0,'child_min_lateral_COM_shift_m':.0325,'utensil_sampled_stage_pass':2,'utensil_grip_verified':False,'matched_continuous_controls':2,'checks_pass':len(checks),'checks_total':len(checks),'actual_body_actions':0,'actual_action_time_measured':False,'physical_breakfast_budget_s':115.625,'independent_NHANES_exam_rows':anth['matched_body_rows'],'measured_LIVS_input_count':0,'production_authorization':False,'body_qualified':False,'seat_bindings':[{'seat':r['seat'],'profile':r['profile'],'strict_continuous_rise_candidate':r['results'][1].get('time',{}).get('status')=='CONTINUOUS_PROXY_PASS','child_fixture_changed_for_comparison':r['child_shift25']} for r in q],'replay':'python source_lock.py; python acquire.py; OPENBLAS_NUM_THREADS=1 python strict_search.py; OPENBLAS_NUM_THREADS=1 python strict_refined.py; OPENBLAS_NUM_THREADS=1 python continuous.py; python child_step.py; OPENBLAS_NUM_THREADS=1 python manipulation.py; python anthropometry.py; python verify.py'}
(D/'TRACK-SUMMARY.json').write_text(json.dumps(summary,indent=2)+'\n');print(len(checks),'checks PASS')
