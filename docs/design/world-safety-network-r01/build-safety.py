import json,gzip,collections
from pathlib import Path
D=Path(__file__).parent
i=json.loads((D/'safety-input.json').read_text())
z=i['zones']; co={c['id']:c for c in i['countries']}; h=json.loads((D/'emergency-W95-input.json').read_text())
hs={x['zone_id']:x for x in h}
assert len(co)==172 and len(z)==len(h)==len(hs)==528
assert collections.Counter(x['kind'] for x in z)=={'urban':356,'rural':172}
assert sum(x['pop'] for x in z if x['kind']=='urban')==350000000
assert sum(x['pop'] for x in z if x['kind']=='rural')==150000000
urban={x['hub']:x for x in z if x['kind']=='urban'}
assert len(urban)==356 and all(x['hub'] is None for x in z if x['kind']=='rural')
roads=i['routes']
assert len(roads)==673 and len({x['id'] for x in roads})==673
def components(edges):
    g={k:set() for k in urban}
    for e in edges:
        assert e['a'] in urban and e['b'] in urban and e['ca']==urban[e['a']]['country'] and e['cb']==urban[e['b']]['country']
        g[e['a']].add(e['b']);g[e['b']].add(e['a'])
    groups=[]; seen=set()
    for a in sorted(g):
        if a in seen:continue
        todo=[a]; seen.add(a);group=[]
        while todo:
            n=todo.pop();group.append(n)
            for v in sorted(g[n]-seen):seen.add(v);todo.append(v)
        groups.append(sorted(group))
    return groups
dom=[e for e in roads if e['domestic']]
assert all(e['ca']==e['cb'] and (e['mode']=='sea' or all(t==e['ca'] for t in e['third_country'])) for e in dom)
scenarios={'domestic_road':[e for e in dom if e['mode']=='road'],'domestic_road_sea':dom,'all_corridors_hypothetically_permitted':roads}
route_review={}
for n,edges in scenarios.items():
    groups=components(edges)
    route_review[n]={'edge_count':len(edges),'components':len(groups),'hubs_with_other_hub':sum(len(g) for g in groups if len(g)>1),'isolated_hubs':sum(len(g)==1 for g in groups),'groups':groups,'actual_response_time':None}
assert route_review['domestic_road']['hubs_with_other_hub']<=route_review['domestic_road_sea']['hubs_with_other_hub']<=route_review['all_corridors_hypothetically_permitted']['hubs_with_other_hub']
dom_groups=route_review['domestic_road_sea']['groups']; group_by_hub={hub:g for g in dom_groups for hub in g}
flags=['waterbody_near','drainage_near','coast_near','forest_potential','water_limited']
counts=collections.Counter()
for x in z:
    u=x['kind']=='urban'; health=hs[x['id']]
    assert health['population']==x['pop'] and health['kind']==x['kind'] and health['country_id']==x['country']
    assert sum(x['age'].values())==x['pop']
    x['medical_request_14d']=health['request_envelope']['emergency']
    x['medical_service_ceiling_W95']=health['service_ceiling']['emergency']
    assert 0<=x['medical_service_ceiling_W95']<=x['medical_request_14d']
    x['safety_profile']=co[x['country']]['safety']
    x['candidate_link_count']=len(group_by_hub[x['hub']])-1 if u else None
    x['review_directions']=['local incident intake','fire and rescue service survey','medical transfer link','public safety and welfare','evacuation/temporary shelter','utility repair and recovery']
    if x['flags'] is not None:
        for f in flags:
            if x['flags'][f]:counts[f]+=1
        x['terrain_survey_context']=[f for f in flags if x['flags'][f]]
    else:x['terrain_survey_context']=None
    x['natural_hazard_rate']=None;x['actual_fire_or_security_staff']=None;x['actual_vehicles_or_facilities']=None;x['actual_shelter_capacity']=None;x['actual_response_time']=None;x['actual_operation_verified']=False
assert sum(x['medical_request_14d'] for x in z)==1000000
def summary(rows):
    return {'population':sum(x['pop'] for x in rows),'zones':len(rows),'medical_request_14d':sum(x['medical_request_14d'] for x in rows),'medical_service_ceiling_W95':sum(x['medical_service_ceiling_W95'] for x in rows),'hubs_with_domestic_other_hub':sum(bool(x['candidate_link_count']) for x in rows),'rural_location_unresolved':sum(x['kind']=='rural' for x in rows)}
out={'source_commit':i['source_commit'],'world':summary(z),'urban':summary([x for x in z if x['kind']=='urban']),'rural':summary([x for x in z if x['kind']=='rural']),'countries':172,'route_review':{n:{k:v for k,v in d.items() if k!='groups'} for n,d in route_review.items()},'terrain_context_counts_urban_only':counts,'terrain_context_unknown':sum(x['flags'] is None for x in z),'minashiro':summary([x for x in z if x['country']=='N08']),'actual_disaster_or_service_verified':False}
def write(n,value): (D/n).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
write('safety-review.json',out)
write('domestic-connectivity-review.json',route_review)
write('country-safety-surveys.json',[{'country_id':cid,'name':c['name'],'public_safety_profile':c['safety'],'review':summary([x for x in z if x['country']==cid]),'actual_capacity_verified':False} for cid,c in co.items()])
(D/'zone-safety-surveys.json.gz').write_bytes(gzip.compress(json.dumps(z,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
print(json.dumps(out,ensure_ascii=False,indent=2))
