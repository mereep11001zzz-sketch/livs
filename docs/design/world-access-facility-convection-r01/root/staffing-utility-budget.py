"""Conditional resource budget independent of candidate routing. No actual supply and no invented qualified workers."""
import json,math,collections,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent.parent
ff='w124-facilities/facility-candidates.json';df='w123-demand/pilot-demand.json';w123='w123-transport/additional-Hstrict-summary.json'
def load(f):return json.loads((P/f).read_text())
f=load(ff);d={r['hub_id']:r for r in load(df)['pilots']}
rows=[]
for hub in ['N18-U04','N21-U05']:
 pop=d[hub]['base_activity_ledger']['groups_by_zone'];workers=sum(x['local_workers'] for x in pop.values());external=sum(x['external_workers'] for x in pop.values())
 picked=[r for r in f['facilities'] if r['hub_id']==hub and r.get('geometry_screen_pass')]
 byrole=collections.Counter();peak_timeline=[0]*1440;power_timeline=[0.]*1440;water=0;entries=[]
 for r in picked:
  x=r['service_requirements'];sim=x['staff_required_simultaneous'];duration=sum(b-a for a,b in r['opening_min'])
  shifts=math.ceil(duration/480);persons=sim*shifts
  byrole[r['role']]+=persons
  for a,b in r['opening_min']:
   for minute in range(a,b):peak_timeline[minute]+=sim;power_timeline[minute]+=x['peak_connected_electric_kw_design']
  water+=x['potable_water_l_day_sizing']
  entries.append({'facility_id':r['facility_id'],'role':r['role'],'simultaneous_staff_design':sim,'open_hours':duration/60,'staff_person_hours':sim*duration/60,'fixed_site_8h_rostered_staff_slots':persons,'assumed_qualified':False,'water_l_design_day':x['potable_water_l_day_sizing'],'power_kw_connected_design':x['peak_connected_electric_kw_design']})
 # These positions represented as a subset of local-worker population ceiling, not additional population.
 # Count upper bound from total local workers only, with no assumption about their existing job or travel.
 slots=sum(byrole.values());pool={str(q):math.floor(workers*q) for q in [0,.1,.25,.5,1]};scenarios={k:{'assumed_worker_budget':v,'roster_slot_shortfall':max(slots-v,0),'integer_budget_enough':v>=slots,'actual_staff_certified':False} for k,v in pool.items()}
  # original role candidate staffing is separately scoped; no new geometric proof.
 orig_rows=[];orig_slots=0;orig_profile=[0]*1440
 old_alloc={r['id']:r for x in load(w123) if x['hub_id']==hub for r in x['facility_allocations']}
 for rr in f.get('original_roles_staffing',[]):
  if rr['hub_id']!=hub:continue
  sim=rr.get('staff_required_simultaneous')
  if sim is None:
   orig_rows.append({'facility_id':rr['facility_id'],'staff_slots':None,'reason':'external transit staffing unknown'});continue
  op=old_alloc[rr['facility_id']]['opening_min'];du=sum(b-a for a,b in op)
  orig_slots+=sim*math.ceil(du/480)
  for a,b in op:
   for minute in range(a,b):orig_profile[minute]+=sim
  orig_rows.append({'facility_id':rr['facility_id'],'staff_slots':sim*math.ceil(du/480),'simultaneous':sim,'opening_hours':du/60})
 all_slots=slots+orig_slots
 all_sensitivity={k:{'assumed_worker_budget':v,'roster_slot_shortfall':max(all_slots-v,0),'integer_budget_enough':v>=all_slots,'actual_staff_certified':False} for k,v in pool.items()}
 rows.append({'hub_id':hub,'original_role_staff_slots_8h_known':orig_slots,'original_role_staff_detail':orig_rows,'combined_known_roster_slots_8h_design':all_slots,'combined_known_staff_peak_simultaneous':max([a+b for a,b in zip(peak_timeline,orig_profile)],default=0),'combined_worker_budget_sensitivity':all_sensitivity,'local_worker_population_ceiling':workers,'outside_job_workers_excluded':external,'passing_additional_sites':len(picked),'fixed_site_peak_staff_simultaneous':max(peak_timeline,default=0),'fixed_site_roster_slots_8h_design':slots,'roster_staff_slots_by_role':dict(byrole),'staff_person_hours':sum(x['staff_person_hours'] for x in entries),'connected_power_kw_peak_conservative':max(power_timeline,default=0),'water_l_design_day':water,'worker_budget_sensitivity':scenarios,'actual_qualified_staff':None,'actual_electric_capacity_kw':None,'actual_water_l_day':None,'other_local_jobs_not_removed':True,'entries':entries})
# Mutation controls: these are prerequisite predicates, not claimed service performance.
def operation_gate(candidate,staff_available,kw_available,water_available):
 return candidate['geometry_screen_pass'] and staff_available is not None and staff_available>=candidate['service_requirements']['staff_required_simultaneous'] and kw_available is not None and kw_available>=candidate['service_requirements']['peak_connected_electric_kw_design'] and water_available is not None and water_available>=candidate['service_requirements']['potable_water_l_day_sizing']
x=next(r for r in f['facilities'] if r['geometry_screen_pass']);q=x['service_requirements'];assert operation_gate(x,q['staff_required_simultaneous'],q['peak_connected_electric_kw_design'],q['potable_water_l_day_sizing'])
tests=[not operation_gate(x,None,q['peak_connected_electric_kw_design'],q['potable_water_l_day_sizing']),not operation_gate(x,q['staff_required_simultaneous'],0,q['potable_water_l_day_sizing']),not operation_gate(x,q['staff_required_simultaneous'],q['peak_connected_electric_kw_design'],0)]
assert all(tests)
out={'status':'Candidate additional-site resource budget only. Fixed-site shifts ≤8h, no staff moving between facilities, no break relief; peak assumes all design loads simultaneously, not modeled consumption. Other facilities/jobs and qualifications not budgeted; workforce fractions sensitivity, not observed availability. All actual operation gates unverified.','source_sha256':{p:hashlib.sha256((P/p).read_bytes()).hexdigest() for p in [ff,df,w123]},'rows':rows,'negative_controls':{'unknown_staff_rejected':tests[0],'power_outage_rejected':tests[1],'water_outage_rejected':tests[2]}}
(P/'w124-root/staffing-utility-budget.json').write_text(json.dumps(out,indent=2)+'\n')
for r in rows:print({k:v for k,v in r.items() if k!='entries'})
