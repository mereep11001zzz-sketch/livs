import json, pathlib, hashlib, collections, sys
base=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '.')
out=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else 'w122-root')
def load(p):
 f=base/p; return json.loads(f.read_text())
def sha(p):return hashlib.sha256((base/p).read_bytes()).hexdigest()
paths={
'hubs':'w121-recovered/routes-source/hubs.json',
'sites':'w121-sites/site-candidate-ledger.json',
'fixed':'w121-transport/output/Hstrict-fixed-facilities.json',
'local':'w121-transport/output/Hstrict-local-facilities.json',
'target10':'w121-transport/output/Hstrict-target10-facilities.json'}
hubs=load(paths['hubs']); sites={r['hub_id']:r for r in load(paths['sites'])}
tables={k:{r['hub_id']:r for r in load(paths[k])['rows']} for k in ('fixed','local','target10')}
ids={h['hub_id'] for h in hubs}; assert len(ids)==397 and all(set(t)==ids for t in tables.values())
roles=('port','airport','rail_station')
def accessyd(r,g):return r['historic_center_access_from_service_site'][str(g)] is not None
def alt(r,k,g=6):return r.get(k,{}).get('local_alternatives',{}).get(f'40km_{g}pct')
def compact(c):
 if c is None:return None
 a=c['access'];return dict(cell_id=c['cell_id'],height_m=c['height_m'],catchment_state=c['catchment_state'],distance_from_original_center_km=c['distance_from_original_center_km'],access_km=a['distance_km'],max_grade_pct=a['max_ground_grade_pct'],unassigned_path_cells=a['unassigned_catchment_cells'])
records=[]; counters={k:collections.Counter() for k in roles}
for h in hubs:
 i=h['hub_id']; f,l,t=(tables[k][i] for k in ('fixed','local','target10'))
 assert all(r['historic_cell_id']==h['cell_id'] and r['urban_population_at_historic_cell_unchanged']==h['urban_at_cell'] and r['urban_catchment_population_unchanged']==h['land_connected_catchment_urban'] for r in (f,l,t))
 fixed=(t['service_site_candidate_cell']==h['cell_id'])
 row=dict(hub_id=i,country_id=h['country_id'],legacy_anchor_cell=h['cell_id'],legacy_anchor_kind=h['kind'],historic_status='unknown_unverified_history',original_urban_population_at_cell=h['urban_at_cell'],frozen_urban_catchment_population=h['land_connected_catchment_urban'],old_transport_candidate_ids=h.get('existing_domestic_route_candidates',[]),target10_service_cell=t['service_site_candidate_cell'],local50_service_cell=l['service_site_candidate_cell'],candidate_status='single_anchor_default' if fixed else 'separate_local_service_candidate',original_anchor_to_service={'ground_6pct':accessyd(t,6),'ground_12pct':accessyd(t,12) },facilities=[])
 if i in sites and sites[i]['preferred_min_radius_candidate'] is None:row['candidate_status']='no_eligible_candidate_under_W121_constraints'
 for k in roles:
  present= k in f; assert present==(k in l)==(k in t)
  if not present:continue
  a,b,c=alt(f,k),alt(l,k),alt(t,k); cnt=counters[k]; cnt['existing_reference_ids']+=1
  for label,x in [('fixed',a),('all50',b),('target10',c)]:cnt[label+'_geometry']+=x is not None
  assert f[k]['provisional_facility_id']==l[k]['provisional_facility_id']==t[k]['provisional_facility_id']
  # Keep a feasible fixed-center facility rather than moving it solely because another center exists.
  selected=a if a else c; origin='legacy_anchor_access' if a else ('new_local_service_access' if c else 'no_geometry_candidate')
  if a: cnt['retained_legacy_access']+=1
  elif c:cnt['new_local_only_geometry']+=1
  else:cnt['unresolved']+=1
  linked6=selected is not None and (origin=='legacy_anchor_access' or accessyd(t,6))
  linked12=selected is not None and (origin=='legacy_anchor_access' or accessyd(t,12))
  cnt['union_geometry']+=selected is not None;cnt['legacy_link6']+=linked6;cnt['legacy_link12']+=linked12
  row['facilities'].append(dict(role=k,facility_reference_id=f[k]['provisional_facility_id'],old_facility_cell=f[k]['old_site_cell'],fixed_40km_6pct=compact(a),all50_40km_6pct=compact(b),target10_40km_6pct=compact(c),non_destructive_union_geometry=compact(selected),selection_basis=origin,legacy_anchor_link6=linked6,legacy_anchor_link12=linked12,formal_status='candidate_only',capacity=None,buildable=None,operational_access=None))
  assert (selected is None)==(origin=='no_geometry_candidate')
 records.append(row)
assert sum(len(r['facilities']) for r in records)==sum(c['existing_reference_ids'] for c in counters.values())
allrefs=[f['facility_reference_id'] for r in records for f in r['facilities']];assert len(allrefs)==len(set(allrefs))
for c in counters.values():
 assert c['union_geometry']==c['retained_legacy_access']+c['new_local_only_geometry']
 assert c['existing_reference_ids']==c['union_geometry']+c['unresolved']
 assert c['legacy_link6']<=c['legacy_link12']<=c['union_geometry']
# deliberately deny duplicated ID, missing population and unsupported roles as validation cases
def gate(records):
 assert len(records)==397 and {r['hub_id'] for r in records}==ids
 assert sum(len(r['facilities']) for r in records)==len(allrefs) and len({f['facility_reference_id'] for r in records for f in r['facilities']})==len(allrefs)
 for r in records:
  h=next(h for h in hubs if h['hub_id']==r['hub_id'])
  assert r['legacy_anchor_cell']==h['cell_id'] and r['original_urban_population_at_cell']==h['urban_at_cell'] and r['frozen_urban_catchment_population']==h['land_connected_catchment_urban']
  assert r['historic_status']=='unknown_unverified_history'
  for f in r['facilities']:assert f['formal_status']=='candidate_only' and f['capacity'] is None and f['operational_access'] is None
gate(records)
import copy
bad=[]
for name in ['duplicate','move_anchor','people','unproven_history','claim_operation']:
 r=copy.deepcopy(records)
 if name=='duplicate':r[0]['facilities'].append(r[0]['facilities'][0])
 if name=='move_anchor':r[0]['legacy_anchor_cell']+=1
 if name=='people':r[0]['frozen_urban_catchment_population']+=1
 if name=='unproven_history':r[0]['historic_status']='historical_downtown_proven'
 if name=='claim_operation':r[0]['facilities'][0]['operational_access']=True
 try:gate(r);ok=False
 except AssertionError:ok=True
 bad.append(dict(case=name,rejected=ok))
assert all(x['rejected'] for x in bad)
summary=dict(scope='W121 coarse Hstrict facilities only; preserves anchor and candidate IDs, not facility build/operation. A 12% historic connector is sensitivity, not road design; unknown history not assumed.',source_hashes={key:sha(p) for key,p in paths.items()},hubs=len(records),facility_references=len(allrefs),by_role={k:dict(counters[k]) for k in roles},classification=dict(collections.Counter(r['candidate_status'] for r in records)),negative_control=bad)
out.mkdir(exist_ok=True);(out/'role-ledger.json').write_text(json.dumps(records,ensure_ascii=False,indent=1)+'\n');(out/'role-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(summary,indent=2))
