import csv,json,gzip,hashlib,subprocess,os,collections,pathlib
D=pathlib.Path(__file__).resolve().parent; R=D.parent; os.chdir(D)
sha='e55d3f06fa900557832c38ad6b18a3dc0f57f37a'; repo=pathlib.Path(os.environ.get('LIVS_REPO',str(R/'livs-geo-cache'))).resolve()
sources={}
def load(p,f=None):
    if f is None: f=D/'source'/pathlib.Path(p).name
    f=pathlib.Path(f)
    raw=f.read_bytes() if f.exists() and f.stat().st_size else subprocess.check_output(['git','-C',str(repo),'show',f'{sha}:{p}'])
    actual=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    want=subprocess.check_output(['git','-C',str(repo),'rev-parse',f'{sha}:{p}'],text=True).strip()
    assert actual==want,(p,want,actual)
    sources[p]={'blob':actual,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
    return json.loads(gzip.decompress(raw) if f.suffix=='.gz' else raw) if f.suffix!='.csv' else list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
def csvwrite(p,rows):
    with open(p,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def idx(rows,key):
    result={x[key]:x for x in rows}; assert len(result)==len(rows),(key,len(rows),len(result));return result
base='docs/design/'
old=idx(load(base+'world-country-ledger-r01/country-ledger.json.gz')['rows'],'country_id')
country=idx(load(base+'world-177-natural-review-r01/ledger/country-ledger-177.json'),'country_id')
hubs=idx(load(base+'world-urban-supply-review-r01/global/hubs.json'),'hub_id')
pop=idx(load(base+'world-urban-supply-review-r01/global/countries.json'),'country_id')
supply=idx(load(base+'world-urban-supply-review-r01/supply/country-supply-screen.csv'),'country_id')
heights=idx(load(base+'world-hub-altitude-coupled-atmosphere-r01/terrain/hub-candidate-ledger.json'),'hub_id')
net=load(base+'world-hub-altitude-coupled-atmosphere-r01/transport/Hstrict-pilots/network-review.json')
routes=load(base+'world-restored-region-comparison-r01/transport/routes.json')
coverage=load(base+'world-urban-centers-hydrostatic-r01/transport/Hstrict/coverage-review.json')
centers=idx(load(base+'world-urban-centers-hydrostatic-r01/urban-centers/urban-center-ledger.json',R/'w122-urban-centers/urban-center-ledger.json'),'hub_id')
decisions=idx(load(base+'world-urban-centers-hydrostatic-r01/urban-centers/urban-center-decision-ledger.json',R/'w122-urban-centers/urban-center-decision-ledger.json'),'hub_id')
scenarios={}
for s in ('normal','power','water'):
    x=load(base+f'world-integrated-readiness-contour-contact-r01/w129-daily/route-{s}-summary.json',R/f'w129-daily/route-{s}-summary.json')
    scenarios[s]=idx(x['rows'],'hub_id')
assert len(country)==177 and len(old)==len(pop)==len(supply)==172
assert set(old)==set(pop)==set(supply) and set(old)<set(country)
assert len(hubs)==len(centers)==len(heights)==397 and set(hubs)==set(centers)==set(heights)
old_hubs={h:x for x,v in old.items() for h in v['people']['urban_hub_ids']}
assert len(old_hubs)==356 and set(old_hubs)<=set(hubs)
legacy_zones={z:x for x,v in old.items() for z in v['people']['zone_ids']}
assert len(legacy_zones)==528
assert all(z.startswith('R-') or z[2:] in old_hubs for z in legacy_zones)
assert all(hubs[h]['country_id']==x for h,x in old_hubs.items())
assert all(set(v)==set(scenarios['normal']) for v in scenarios.values())
assert len(scenarios['normal'])==6
assert net['graph']['all397_with_W107']==[357]+[1]*40
network_extras={r['hub_id'] for r in routes['candidate_routes']}-set(old_hubs)
assert network_extras=={'P124-W105-C01'}
network_candidate_ids=set(old_hubs)|network_extras
assert len(network_candidate_ids)==357 and len(set(hubs)-network_candidate_ids)==40
assert set(country)-set(old)=={'P143','P144','P145','P146','P147'}
counts=collections.Counter(x['country_id'] for x in hubs.values())
assert all(counts[x]==country[x]['W105_hubs_unchanged'] for x in country)
assert all(pop[x]['urban']==country[x]['W105_grid_urban_unchanged'] and pop[x]['rural']==country[x]['W105_grid_rural_unchanged'] for x in old)
assert sum(country[x]['W105_grid_urban_unchanged'] for x in country)==350000000
assert sum(country[x]['W105_grid_rural_unchanged'] for x in country)==150000000
assert sum(v['people']['urban_candidate'] for v in old.values())==350000000
assert sum(v['people']['rural_candidate'] for v in old.values())==150000000
new_names={'P143':'オマーン','P144':'アラブ首長国連邦','P145':'クウェート','P146':'カタール','P147':'パレスチナ'}
rows=[]; zones=[]; hs=[]; daily=[]
for x,v in country.items():
    p=pop.get(x); legacy=old.get(x); s=supply.get(x)
    rows.append(dict(country_id=x,stable_grid_index=v['stable_grid_index'],livs_name=v['name_ja'],real_model=p['real_model'] if p else new_names[x],legacy_district_count=len(legacy['people']['zone_ids']) if legacy else 0,legacy_hub_count=len(legacy['people']['urban_hub_ids']) if legacy else 0,W105_hub_count=counts[x],W105_added_hub_count=counts[x]-(len(legacy['people']['urban_hub_ids']) if legacy else 0),W101_population_candidate=legacy['people']['population_candidate'] if legacy else None,W105_population_legacy_grid=v['W105_grid_population_unchanged'] if legacy else None,W105_urban_grid=v['W105_grid_urban_unchanged'] if legacy else None,W105_rural_grid=v['W105_grid_rural_unchanged'] if legacy else None,W105_grid_vs_W101_delta=v['W105_grid_population_unchanged']-legacy['people']['population_candidate'] if legacy else None,W101_household_candidate=legacy['people']['household_count_candidate'] if legacy else None,W105_supply_water_L_14d_comparison=s['water_L_14d_new'] if s else None,W105_supply_food_meal_eq_comparison=s['food_meal_eq_new'] if s else None,W105_supply_power_Wh14d_comparison=s['power_Wh14d_new'] if s else None,actual_supply_verified=False,actual_facilities_verified=False,city_names_and_districts='legacy_candidate_needs_reconcile' if legacy else 'new_country_no_district_or_hub_input',population_status='legacy_grid_comparison_not_W130_migration_candidate' if legacy else 'blocked_unknown'))
for z,x in legacy_zones.items():
    urban=z.startswith('U-'); h=z[2:] if urban else None
    zones.append(dict(zone_id=z,country_id=x,stable_grid_index=country[x]['stable_grid_index'],hub_id=h,zone_class='urban' if urban else 'rural aggregate',W101_status='legacy_design_candidate',W105_status='hub_identity_preserved_not_district_successor' if urban else 'legacy_rural_aggregate_not_spatial_reallocation',W130_adopted=False))
for h,v in hubs.items():
    x=v['country_id']; c=centers[h]; a=heights[h]; dec=decisions.get(h)
    assert v['cell_id']==a['cell_id']==c['old_cell_id']
    assert x==a['country_id']==c['country_id']
    hs.append(dict(hub_id=h,country_id=x,stable_grid_index=country[x]['stable_grid_index'],source_kind=v['kind'],W101_zone_id='U-'+h if h in old_hubs else None,W105_map_index=v['map_index'],W105_cell_id=v['cell_id'],longitude=v['longitude'],latitude=v['latitude'],W105_assigned_urban_candidate=v['land_connected_catchment_urban'],W120_K5_height_m=a['K5_height_m'],W120_Hstrict_height_candidate_m=a['Hstrict']['height_m'],W122_service_candidate_cell=c['candidate_cell_id'],W122_focus=c['focus'],W122_decision=dec['status'] if dec else c['recommendation_status'],W120_network_status='old356_network_candidate_not_operational' if h in old_hubs else ('W107_candidate_connection_not_operational' if h in network_extras else 'W120_unevaluated_interhub_connection'),W129_pilot=h in scenarios['normal'],actual_center_adopted=False,actual_capacity_verified=False,actual_travel_verified=False))
for s,v in scenarios.items():
    for h,x in v.items():
        t=x['totals']; assert h in hubs
        daily.append(dict(scenario=s,hub_id=h,country_id=hubs[h]['country_id'],requested_tours=t['requested_tours'],home_returned=t['home_returned'],out_no_path=t['out_no_path'],out_facility_queue=t['out_facility_queue'],staff_workers=x['staff_workers'],staff_arrived=x['staff_arrived'],staff_full_work_span=x['staff_full_work_span'],staff_tours_returned=x['staff_tours_returned'],result_scope='W129_synthetic_local_fixture_not_global_or_runtime'))
def report():
    return {'snapshot':sha,'design_candidate_only':True,'countries':len(rows),'previous_country_ids':len(old),'new_country_ids':sorted(set(country)-set(old)),'legacy_zones':len(zones),'legacy_hubs':len(old_hubs),'W105_hubs':len(hs),'retained_hubs':len(old_hubs),'added_hubs':len(hubs)-len(old_hubs),'W120_network_component_size':357,'W120_network_unevaluated':40,'W120_additional_network_hub_identity':sorted(network_extras),'W120_unevaluated_hub_ids':sorted(set(hubs)-network_candidate_ids),'W122_all_hubs_local_access_analysis':coverage['hubs_preserved'],'W105_urban':350000000,'W105_rural':150000000,'W122_sameowner_assigned_urban':coverage['assigned_catchment_urban_total'],'W122_urban_unassigned':350000000-coverage['assigned_catchment_urban_total'],'W129_six_pilot_ids':sorted(scenarios['normal']),'source_count':len(sources),'scenarios':{s:{k:sum(x[k] for x in daily if x['scenario']==s) for k in ('requested_tours','home_returned','out_no_path','out_facility_queue','staff_workers','staff_arrived','staff_full_work_span')} for s in scenarios}}
for name,v in [('country-urban-supply-crosswalk.csv',rows),('legacy-district-crosswalk.csv',zones),('hub-crosswalk.csv',hs),('W129-pilot-results.csv',daily)]: csvwrite(name,v)
json.dump(report(),open('validation.json','w'),ensure_ascii=False,indent=2)
json.dump({'fixed_commit':sha,'files':sources},open('source-provenance.json','w'),ensure_ascii=False,indent=2)
print(json.dumps(report(),ensure_ascii=False,indent=2))
