import json,gzip,collections
from pathlib import Path
D=Path(__file__).parent
i=json.loads((D/'culture-input.json').read_text());l={x['id']:x for x in json.loads((D/'leisure-W96-input.json').read_text())};z=i['zones'];c={x['id']:x for x in i['countries']};hist={x['id'] for x in i['historical_regions']}
assert len(c)==172 and len(hist)==17 and len(z)==len(l)==528
assert collections.Counter(x['kind'] for x in z)=={'urban':356,'rural':172}
assert sum(x['pop'] for x in z if x['kind']=='urban')==350000000 and sum(x['pop'] for x in z if x['kind']=='rural')==150000000
assert len({x['id'] for x in i['brands']})==224
assert sum(x['culture_prototype'] is not None for x in c.values())==30
for x in c.values():
    if x['culture_prototype']: assert set(x['culture_prototype']['history_context'].split(','))<=hist
cats=['community','sport','arts_view','creation','nature','regional_travel']
# Alternative weights are fictional demand envelopes, not actual preference by country or person.
scenarios={'balanced':[25,20,15,15,15,10],'community_creation':[30,16,12,24,12,6],'travel_nature':[18,15,12,10,25,20]}
def split(n,w):
    den=sum(w);v=[n*x//den for x in w]
    for j in sorted(range(len(w)),key=lambda j:(-(n*w[j]%den),j))[:n-sum(v)]:v[j]+=1
    return dict(zip(cats,v))
for x in z:
    p=l[x['id']];assert p['pop']==x['pop'] and p['country']==x['country'] and p['kind']==x['kind']
    x['demand_14d']=p['demand'];x['prior_W96_service_ceiling']=p['prior_commercial_ceiling']
    x['category_scenarios']={k:split(p['demand'],w) for k,w in scenarios.items()}
    x['regional_travel_direction']='domestic corridor candidate' if x['local_route_candidates'] else ('urban domestic connection not established' if x['kind']=='urban' else 'rural location unresolved')
    x['culture_basis']='W69 prototype only' if c[x['country']]['culture_prototype'] else 'local cultural history needs authored evidence'
    x['survey_directions']=['neighborhood park/public room','sport court/club','gallery/library/venue','workshop/studio','nature access subject to conservation','regional event/travel survey']
    x['actual_facilities']=None;x['actual_visitor_count']=None;x['actual_cultural_preference']=None;x['actual_venue_capacity']=None
for cid,v in c.items():assert sum(x['demand_14d'] for x in z if x['country']==cid)==v['leisure_demand']
assert sum(x['demand_14d'] for x in z)==81000000
assert sum(x['prior_W96_service_ceiling'] for x in z)==10475952
def agg(rows):
    return {'zones':len(rows),'pop':sum(x['pop'] for x in rows),'leisure_demand':sum(x['demand_14d'] for x in rows),'prior_W96_service_ceiling':sum(x['prior_W96_service_ceiling'] for x in rows),'scenarios':{s:{k:sum(x['category_scenarios'][s][k] for x in rows) for k in cats} for s in scenarios},'travel_context':dict(collections.Counter(x['regional_travel_direction'] for x in rows))}
r={'source_commit':i['source_commit'],'countries':172,'culture_prototypes':30,'local_cultures_undetermined':142,'historic_region_references':17,'brands':224,'category_scenario_weights':scenarios,'world':agg(z),'urban':agg([x for x in z if x['kind']=='urban']),'rural':agg([x for x in z if x['kind']=='rural']),'minashiro':agg([x for x in z if x['country']=='N08']),'actual_culture_venue_verified':False}
def save(f,x):(D/f).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
save('culture-review.json',r)
save('country-culture-surveys.json',[{'id':cid,'name':v['name'],'culture_prototype':v['culture_prototype'],'nearest_history_survey':v['nearest_history_survey'],'protection_candidate_km2':v['protection_candidate_km2'],'review':agg([x for x in z if x['country']==cid]),'actual_culture_or_venues_verified':False} for cid,v in c.items()])
(D/'zone-culture-surveys.json.gz').write_bytes(gzip.compress(json.dumps(z,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
print(json.dumps(r['world'],ensure_ascii=False))
