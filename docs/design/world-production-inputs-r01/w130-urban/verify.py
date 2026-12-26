import csv,json,collections,copy
def table(n): return list(csv.DictReader(open(n,encoding='utf-8')))
c=table('country-urban-supply-crosswalk.csv');h=table('hub-crosswalk.csv');z=table('legacy-district-crosswalk.csv');d=table('W129-pilot-results.csv')
def validate(c,h,z,d):
    ci={x['country_id']:x for x in c}
    hi={x['hub_id']:x for x in h}
    zi={x['zone_id']:x for x in z}
    assert len(c)==len(ci)==177
    assert len(h)==len(hi)==397
    assert len(z)==len(zi)==528
    assert len({x['stable_grid_index'] for x in c})==177
    assert len({x['W105_map_index'] for x in h})==397
    assert sum(int(x['W105_urban_grid'] or '0') for x in c)==350000000
    assert sum(int(x['W105_rural_grid'] or '0') for x in c)==150000000
    for v in c:
        country=v['country_id']
        assert sum(x['country_id']==country for x in h)==int(v['W105_hub_count'])
        assert sum(x['country_id']==country for x in z)==int(v['legacy_district_count'])
        if country in {'P143','P144','P145','P146','P147'}: assert v['population_status']=='blocked_unknown' and not v['W105_population_legacy_grid'] and not v['W105_supply_water_L_14d_comparison']
    assert sum(bool(x['W101_zone_id']) for x in h)==356
    assert sum(x['W120_network_status']=='W120_unevaluated_interhub_connection' for x in h)==40
    assert [x['hub_id'] for x in h if x['W120_network_status']=='W107_candidate_connection_not_operational']==['P124-W105-C01']
    for x in h:
        assert x['stable_grid_index']==ci[x['country_id']]['stable_grid_index']
        assert x['actual_center_adopted']==x['actual_capacity_verified']==x['actual_travel_verified']=='False'
        if x['W101_zone_id']: assert zi[x['W101_zone_id']]['hub_id']==x['hub_id'] and zi[x['W101_zone_id']]['country_id']==x['country_id']
    assert len(d)==18 and len({(x['scenario'],x['hub_id']) for x in d})==18
    for x in d: assert x['hub_id'] in hi and x['country_id']==hi[x['hub_id']]['country_id'] and hi[x['hub_id']]['W129_pilot']=='True'
    return True
assert validate(c,h,z,d)
tests=[]
for name,which,row,key,value in [('duplicate_country',0,0,'country_id',c[1]['country_id']),('duplicate_hub',1,0,'hub_id',h[1]['hub_id']),('duplicate_zone',2,0,'zone_id',z[1]['zone_id']),('population_leak',0,0,'W105_urban_grid','1'),('invent_new_nation_supply',0,next(i for i,x in enumerate(c) if x['country_id']=='P143'),'W105_supply_water_L_14d_comparison','1'),('wrong_country',1,0,'country_id',c[1]['country_id']),('false_adoption',1,0,'actual_center_adopted','True'),('false_network_pass',1,next(i for i,x in enumerate(h) if x['W120_network_status']=='W120_unevaluated_interhub_connection'),'W120_network_status','W107_candidate_connection_not_operational'),('pilot_mislink',3,0,'hub_id','does-not-exist')]:
    t=copy.deepcopy([c,h,z,d]); t[which][row][key]=value
    try:validate(*t); raise RuntimeError(name+' erroneously passed')
    except (AssertionError,KeyError): tests.append({'test':name,'status':'correctly_rejected'})
json.dump({'positive_baseline':'pass','negative_tests':tests},open('independent-negative-tests.json','w'),indent=2,ensure_ascii=False)
