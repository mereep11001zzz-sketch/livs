import collections,csv,gzip,json,hashlib
from pathlib import Path
D=Path(__file__).parent; P=D/'inputs'
source=json.loads((D/'source-inventory.json').read_text())
def get(p):
 f=P/p.replace('/','__')
 if f.suffix=='.tsv':return list(csv.DictReader(f.read_text().splitlines(),delimiter='\t'))
 return json.loads(gzip.decompress(f.read_bytes()) if f.suffix=='.gz' else f.read_text())
def norm(x):
 k=x.get('kind')
 if k is not None:
  assert k in ('urban','rural','urban_catchment','nonurban_aggregate'),k
  k={'urban_catchment':'urban','nonurban_aggregate':'rural'}.get(k,k)
 return x.get('zone_id',x.get('id')),x.get('country_id',x.get('country')),x.get('population',x.get('pop')),k
j=get('world-employment-r01/zone-employment-envelopes.json')
base={norm(x)[0]:x for x in j}
assert len(base)==528
assert collections.Counter(x['kind'] for x in j)=={'urban':356,'rural':172}
assert sum(x['population'] for x in j)==500000000
assert sum(x['population'] for x in j if x['kind']=='urban')==350000000
assert sum(x['population'] for x in j if x['kind']=='rural')==150000000
checks=[]; problems=[]; layers={}
def ck(group,id_,v):
 checks.append((group,id_,bool(v)))
 if not v:problems.append((group,id_))
paths={
'W86':'world-utilities-r01/utility-zone-candidates.json','W87':'world-food-r01/food-demand-zones.json','W92':'world-demography-r01/household-zone-candidates.json','W93':'world-housing-r01/zone-housing-comparison.json.gz','W94':'world-education-r01/zone-education-envelopes.json.gz','W95':'world-health-r01/zone-health-envelopes.json.gz','W96':'world-commerce-r01/zone-commerce-review.json.gz','W97':'world-safety-network-r01/zone-safety-surveys.json.gz','W98':'world-digital-r01/zone-digital-surveys.json.gz','W99':'world-culture-r01/zone-culture-surveys.json.gz'}
for label,p in paths.items():
 rows=get(p);m={norm(x)[0]:x for x in rows};layers[label]=m
 ck('layer',label,len(rows)==len(m)==528 and set(m)==set(base))
 for k,x in m.items():
  _,c,pop,kind=norm(x);bk=base[k]
  ck('zone identity',label+':'+k,c==bk['country_id'] and pop==bk['population'] and (kind==bk['kind'] if kind is not None else label=='W87'))
# same national population and urban catchments
national={x['country_id']:x for x in get('world-business-generation-r01/national-demand-envelopes.tsv')}
cities=get('world-cities-r01/urban-centers.tsv');hubs={x['hub_id']:x for x in cities}
ck('root','172 countries',len(national)==172);ck('root','356 hubs',len(hubs)==len(cities)==356)
for k,v in base.items():
 if v['kind']=='urban':
  h=hubs.get(v['hub_id']);ck('city identity',k,h is not None and h['country_id']==v['country_id'] and int(h['catchment_urban_total'])==v['population'])
for cid,n in national.items():
 group=[x for x in j if x['country_id']==cid]
 ck('country population',cid,sum(x['population'] for x in group)==int(n['population']) and sum(x['population'] for x in group if x['kind']=='urban')==int(n['urban_population']))
 for cat in ['grocery','diner','repair','clothes','leisure']:
  ck('country demand',cid+':'+cat,sum(layers['W96'][x['zone_id']]['demand'][cat] for x in group)==int(n[cat]))
 for cat in ['grocery','diner']:
  key='grocery_meal_envelope_14d' if cat=='grocery' else 'restaurant_meal_envelope_14d'
  ck('W87 national food',cid+':'+cat,sum(layers['W87'][x['zone_id']][key] for x in group)==int(n[cat]))
for k,jj in base.items():
 u,f,d,h,e,m,co,s,dig,cult=[layers[x][k] for x in paths]
 ck('household chain',k,d['household_count_candidate']==h['household_need']==e['household_candidate_count']==co['households']==s['households']==dig['households']==cult['households'])
 ck('age chain',k,sum(e['age_youth_bands'].values())==jj['age_cohorts']['0_17'] and m['age_cohorts']==jj['age_cohorts']==s['age'])
 ck('food continuity',k,f['grocery_meal_envelope_14d']==co['demand']['grocery'] and f['restaurant_meal_envelope_14d']==co['demand']['diner'])
 ck('emergency continuity',k,m['request_envelope']['emergency']==s['medical_request_14d'] and m['service_ceiling']['emergency']==s['medical_service_ceiling_W95'])
 ck('digital continuity',k,u['simultaneous_connection_envelope']==dig['connection_envelope']==cult['communication_envelope'])
 ck('leisure continuity',k,co['demand']['leisure']==cult['demand_14d'] and co['scenarios']['base']['leisure']['service_ceiling']==cult['prior_W96_service_ceiling'])
 ck('actor role caps',k,co['skill_S']==jj['local_group_match_ceiling']['S'] and co['skill_R']==jj['local_group_match_ceiling']['R'] and dig['role_D']==jj['local_group_match_ceiling']['D'] and cult['role_E']==jj['local_group_match_ceiling']['E'])
 ck('education urban-kind guard',k,e['kind']==jj['kind'] and e['stage_demand_seats']['childcare']==(e['age_youth_bands']['0_5']*(40 if jj['kind']=='urban' else 30)+50)//100)
# some rounding methods differ in ties; preserve actual discrepancy rather than force results
brands=get('world-brands-r01/organization-candidates.json');ids={x['id'] for x in brands}
ck('root','224 unique brands',len(brands)==len(ids)==224)
roads=get('world-transport-r01/road-corridors.json');sea=get('world-transport-r01/sea-corridors.json')
for e in roads+sea:
 ck('transport endpoints',e['id'],e['from_hub'] in hubs and e['to_hub'] in hubs and hubs[e['from_hub']]['country_id']==e['from_country'] and hubs[e['to_hub']]['country_id']==e['to_country'])
totals={'population':sum(x['population'] for x in j),'urban':350000000,'rural':150000000,'countries':len(national),'urban_centers':len(hubs),'zones':len(base),'households':sum(x['household_count_candidate'] for x in layers['W92'].values()),'brands':len(ids),'grocery':sum(x['demand']['grocery'] for x in layers['W96'].values()),'diner':sum(x['demand']['diner'] for x in layers['W96'].values()),'clinic':sum(x['request_envelope']['primary']+x['request_envelope']['specialist'] for x in layers['W95'].values()),'emergency':sum(x['medical_request_14d'] for x in layers['W97'].values()),'leisure':sum(x['demand_14d'] for x in layers['W99'].values()),'potential_simultaneous_connections':sum(x['connection_envelope'] for x in layers['W98'].values()),'road_candidates':len(roads),'sea_candidates':len(sea)}
counts={g:{'pass':sum(a==g and v for a,_,v in checks),'fail':sum(a==g and not v for a,_,v in checks)} for g in sorted({a for a,_,_ in checks})}
out={'source_commit':source['source_commit'],'totals':totals,'check_count':len(checks),'passed':sum(v for _,_,v in checks),'failed':len(problems),'by_group':counts,'failures':problems,'claim_scope':'saved design datasets only; no implementation or product verification','input_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in P.iterdir()}}
(D/'continuity-audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='input_sha256' and k!='failures'},ensure_ascii=False,indent=2));print(problems[:15])
