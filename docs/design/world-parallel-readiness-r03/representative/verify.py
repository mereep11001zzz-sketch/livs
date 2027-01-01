import pathlib,json,hashlib
D=pathlib.Path(__file__).parent;J=lambda n:json.loads((D/n).read_text())
M=J('motion-results.json');R=J('reach-near-results.json');old=J('r02-results.json');b=J('r02-bridge-results.json');checks=[]
def ck(n,v):
 checks.append({'name':n,'pass':bool(v)});assert v,n
for f in J('SOURCE-LOCK.json')['files']:ck('source '+f['copy'],hashlib.sha256((D/f['copy']).read_bytes()).hexdigest()==f['sha256'])
bind=[];controls=0;strict=[];alt=0;orig=0;reachorig=0;reachnear=0;reposition=0;prelean=0
for x in M['rows']:
 o=next(z for z in old['assigned_trajectories'] if z['seat']==x['seat']);q=next(z for z in R['rows'] if z['seat']==x['seat'])
 ck(x['seat']+' profile identity',x['profile']==o['profile']==q['profile']);ck(x['seat']+' old failure kept',o['transfer_pulled']['status']=='SAMPLED_PROXY_FAIL' and o['transfer_pulled']['invalid_sample_count']==x['original_R02_invalid'])
 ischild=x['profile']=='C10-hypothetical';u=x['unchanged_footrest'];ck(x['seat']+' unchanged status',u['status']==('NO_PASSING_COARSE_PATH' if ischild else 'SAMPLED_PROXY_PASS'))
 if ischild:
  ck(x['seat']+' 35cm relocation reject',x['moved_footrest_counterfactual']['status']=='NO_PASSING_COARSE_PATH')
  y=x['shift25_footrest_counterfactual'];ck(x['seat']+' 25cm branch separate',y['status']=='SAMPLED_PROXY_PASS' and y['footrest_shift_m']==.25);alt+=1
 else:
  y=u;orig+=1;ck(x['seat']+' original fixture retained',not y['footrest_moved']);ck(x['seat']+' seated reposition 81/81',len(y['seated_reposition_samples'])==81 and all(r['status']=='PASS' for r in y['seated_reposition_samples']));reposition+=1
 ck(x['seat']+' prelean 81/81',len(y['prelean_samples'])==81 and all(r['status']=='PASS' for r in y['prelean_samples']));prelean+=1
 ck(x['seat']+' rise 161/161',len(y['samples'])==161 and all(r['status']=='PASS' for r in y['samples']))
 ck(x['seat']+' fixed feet',all(r['joints']['A']==y['samples'][0]['joints']['A'] for r in y['samples']))
 ck(x['seat']+' matched control triple',len(y['controls'])==3 and all(c['pass'] for c in y['controls']));controls+=3
 allrows=y['samples']+y['prelean_samples']+y['seated_reposition_samples']
 strict.append({'seat':x['seat'],'min_clearance_m':min(r['min_clearance_m'] for r in allrows),'same_pose_pass_at_1mm':all(r['min_clearance_m']>=-.001 for r in allrows),'scope':'clearance-only stricter screen, no re-optimization'})
 for a in q['candidate_targets']:
  expected=x['profile']=='P1800';actual=a['status']=='FIXED_POSE_REACH_WITH_LEAN_SCREEN_PASS';ck(x['seat']+' target '+str(a['target_offset_m']),actual==expected)
  if actual:
   ck(x['seat']+' target + blocker '+str(a['target_offset_m']),a['point_on_table_top'] and a['same_arm_blocker_detected'] and len(a['lean_samples'])==61)
   controls+=1;reachorig+=a['target_offset_m']==.22;reachnear+=1
 bind.append({'seat':x['seat'],'profile':x['profile'],'same_fixture_path_candidate':u['status']=='SAMPLED_PROXY_PASS','changed_fixture_candidate':ischild,'original_target_reach_candidate':x['profile']=='P1800'})
ck('exact six reservations',len(bind)==6 and len({x['seat'] for x in bind})==6)
ck('time unchanged',b['world_time_seconds']==900 and b['physical_budget_s']==115.625 and b['actual_action_time_measured']==False)
summary={'scope':'geometric sensitivity only, no dynamic bodily acceptance or product qualification','source_r02':'75ac81981f2384b8651a85f1d55d7bccd2826445','unchanged_fixture_motion_pass':orig,'unchanged_fixture_motion_total':6,'counterfactual_footrest_shift25_pass':alt,'counterfactual_shift35_pass':0,'prelean_pass':prelean,'seated_slide_proxy_pass':reposition,'original_target_reach_pass':reachorig,'target_offsets_pass':reachnear,'target_offsets_total':24,'matched_controls_pass':controls,'checks_pass':len(checks),'checks_total':len(checks),'strict_clearance_same_pose':strict,'actual_body_actions':0,'actual_action_time_measured':False,'physical_breakfast_budget_s':115.625,'production_authorization':False,'body_qualified':False,'seat_bindings':bind,'replay':'OPENBLAS_NUM_THREADS=1 python motion.py; OPENBLAS_NUM_THREADS=1 python reach.py; OPENBLAS_NUM_THREADS=1 python reach_near.py; python verify.py'}
(D/'TRACK-SUMMARY.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n');(D/'verification.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n');print(summary)
