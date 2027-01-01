"""Independent R02 cross-track handoff check. Never promotes synthetic/candidate data."""
import sys,pathlib,json,csv,hashlib,copy,collections,math
P=pathlib.Path(__file__).parent;W=P.parent;prev=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else W.parent/'parallel-r01'
def js(p):return json.load(open(p))
def tsv(p):return list(csv.DictReader(open(p),delimiter='\t'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(k,e,a):
 tests.append(dict(name=k,expected=e,observed=a,passed=e==a))
tests=[]
# prior population and temporal-spatial keys exact; candidate water never production.
S=W/'supply';C=W/'climate';B=W/'representative';A=W/'contract'
orig={r['country_id']:r for r in tsv(prev/'supply/country-dependency-177.tsv')}
prior_c=tsv(prev/'climate/results/country-month-handoff.tsv');prior_i=tsv(prev/'climate/results/intake-month-handoff.tsv')
idx=collections.defaultdict(list)
for r in prior_i:idx[(r['country_id'],r['hub_id'],r['intake_cell'])].append(r)
for r in tsv(S/'priority-p0-bound.tsv'):
 old=orig[r['country_id']]
 check('P0 '+r['country_id'],int(old['P0_W130_population']),int(r['population_P0']))
 check('P1 separate '+r['country_id'],int(old['P1_population_alternative']),int(r['population_P1_alternative']))
 check('gap '+r['country_id'],int(old['no_new_source_unmet_kg']),int(r['food_gap_kg']))
 check('no actual or adoption '+r['country_id'],True,r['actual_supply']=='False' and r['P1_adopted']=='False')
rows=tsv(S/'hub-intake-crosswalk.tsv');check('22 distinct hubs',22,len({(r['country_id'],r['hub_id']) for r in rows}))
missing=[]
for r in rows:
 k=(r['country_id'],r['hub_id'],r['candidate_intake_cell']);match=idx[k]
 check('intake row match '+r['hub_id'],int(r['matched_old_diagnostic_months']),len(match))
 check('intake scope '+r['hub_id'],True,r['qualification']=='DIAGNOSTIC_ONLY' and r['actual_intake']=='False')
 if not match:
  missing.append(r['hub_id'])
  check('unknown water not 0 '+r['hub_id'],True,r['min_diagnostic_runoff_m3_world_month']=='UNKNOWN' and r['max_diagnostic_runoff_m3_world_month']=='UNKNOWN')
 else:
  check('old uptake not authorized '+r['hub_id'],True,all(x['allow_as_supply']=='False' and x['withdrawal_qualified']=='False' for x in match))
  check('matching min '+r['hub_id'],True,abs(min(float(x['runoff_upstream_m3']) for x in match)-float(r['min_diagnostic_runoff_m3_world_month']))<1e-4)
  check('matching max '+r['hub_id'],True,abs(max(float(x['runoff_upstream_m3']) for x in match)-float(r['max_diagnostic_runoff_m3_world_month']))<1e-4)
check('missing intake IDs',['N06-U03','N06-W105-C01'],sorted(missing))
air=js(C/'TRACK-SUMMARY.json');remap=js(P/'COUPLING-BOUNDARY.json')
check('dry candidate not global',False,air['global_qualified']);check('F06 from Q01',0,air['f06_qualified_rows_produced']);check('F06 from coupling',0,remap['actual_F06_output_rows']);check('actual supply gate',0,remap['actual_supply_admissions'])
# The actual representative re-evaluation aligns with R01 distinct seat IDs and exact schedule.
old=js(prev/'representative/candidate-input.json');body=js(B/'results.json');bridge=js(B/'bridge-results.json')
before={s['seat_id']:s for v in old['variants'] for s in v['seats']}
bud={r['actor']:r for r in js(P/'TIME-PLAN-BUDGETS.json') if r['plan_id'] in ['W131-PLAN-01','W131-PLAN-03','W131-PLAN-05']}
check('old candidate exact bytes',sha(prev/'representative/candidate-input.json'),sha(B/'r01-input.json'))
check('time bridge exact 115.625',115.625,bridge['physical_budget_s']);check('body measured duration',False,bridge['actual_action_time_measured'])
body_by={r['seat']:r for r in body['assigned_trajectories']}
check('six independent assigned seat trials',set(before),set(body_by)) if False else check('six independent assigned seat trials',sorted(before),sorted(body_by))
body_summary=[]
for r in bridge['rows']:
 seat=before[r['seat']];b=bud[seat['reference_actor']];trial=body_by[r['seat']]
 check('profile binding '+r['seat'],seat['hypothetical_profile_id'],r['profile'])
 check('plan budget '+r['seat'],b['physical_time_budget_real_seconds']['decimal'],bridge['physical_budget_s'])
 check('source route still unoccupied '+r['seat'],'R01 unoccupied 2D only',r['route_clearance_status'])
 # A time budget is not a movement/meal result.
 for t in r['time_budget_only']:
  residual=bridge['physical_budget_s']-t['roundtrip_walk_s']-t['transitions_s']
  check('sensitivity residual '+r['seat']+str(t['assumed_walking_speed_mps']),True,abs(residual-t['budget_residual_s'])<1e-9)
 body_summary.append({'seat':r['seat'],'profile':r['profile'],'actor':seat['reference_actor'],'plan_id':b['plan_id'],'budget_s':bridge['physical_budget_s'],'dining_proxy':trial['dining']['status'],'pulled_proxy':trial['pulled']['status'],'sampled_transfer':trial['transfer_pulled']['status'],'meal_arm_proxy':r['meal_arm_proxy']['status'],'actual_pose_verified':False,'actual_consumed':False})
# Read the newly issued independent synthetic adapter registry; no numeric match makes it a live record.
sys.path.insert(0,str(A))
from adapter import Oracle
trust=js(A/'fixture-trust-pin.json');registry=js(A/'fixture-authority-registry.json');payloads=js(A/'fixture-original-payloads.json');journal=js(A/'fixture-commit-ledger.json')
o=Oracle(trust,registry,payloads,journal)
by={r['source_key']:r for r in registry['issues']}
for name in ['planet-baseline-fixture','clock-sample-fixture','cabinet-contact-fixture']:
 q=by[name];res=o.resolve(q);check('issued fixture '+name,'IDENTITY_RESOLVED_FIXTURE',res['code']);check('fixture no AUTH '+name,False,res['production_authorization'])
clock=payloads['clock-sample-fixture']['record']
check('fixture clock matches adopted rate',[288,37],[int(clock['rate_numerator']),int(clock['rate_denominator'])])
check('fixture planet radius matches adopted number',1250000,payloads['planet-baseline-fixture']['record']['radius_m'])
# Metadata and numeric matching does not create binding to actual country grid or breakfast object.
r=by['cabinet-contact-fixture'];q=copy.deepcopy(r);q['world']='world:w131-fixture'
check('cannot reuse cabinet contact for representative context','REFERENCE_UNRESOLVED',o.resolve(q)['code'])
for seat in before.values():
 q=copy.deepcopy(r);q['record_id']=seat['entity_id']
 check('unissued seat contact '+seat['entity_id'],'REFERENCE_UNRESOLVED',o.resolve(q)['code'])
for name in ['planet-baseline-fixture','clock-sample-fixture']:
 r=by[name];ret=o.adapt_source(r['contract'],r['kind'],'live-world-unissued',payloads[name]);check('cannot promote source '+name,'IDENTITY_NOT_ISSUED',ret['code'])
out={'scope':'cross-track exact prior identity, design values, refusal; no production','tests':tests,'passed':sum(t['passed'] for t in tests),'failed':sum(not t['passed'] for t in tests),'candidate_intake_hubs':len(rows),'candidate_intake_missing':missing,'existing_months_joined':sum(int(r['matched_old_diagnostic_months']) for r in rows),'assigned_body_summary':body_summary,'actual_supply':False,'actual_life_action':False,'actual_F06_output':0,'actual_authority':False,'production_authorization':False,'track_inputs':{str(p.relative_to(W)):sha(p) for p in [S/'priority-p0-bound.tsv',S/'hub-intake-crosswalk.tsv',C/'TRACK-SUMMARY.json',P/'COUPLING-BOUNDARY.json',B/'results.json',B/'bridge-results.json',A/'fixture-authority-registry.json',A/'fixture-trust-pin.json']}}
(P/'R02-CROSS-TRACK-JOIN.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('cross tests',out['passed'],out['failed'])
for t in tests:
 if not t['passed']:print(t)
assert all(t['passed'] for t in tests)
