import json,csv,sys,hashlib
from pathlib import Path
D=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent.parent
O=Path(__file__).parent
def j(p):return json.loads(p.read_text())
r=j(O/'country-industry-review-candidates.json');h=j(O/'hub-industry-surveys.json');paths=j(O/'market-route-surveys.json')
s=j(O/'input-candidate-snapshot.json');prev=j(D/'world-land-use-r01/country-land-use-candidates.json');P={x['country_id']:x for x in prev}
t={x['id']:x for x in s['tech']}; b={x['id']:x for x in s['brands']}
hub={x['hub_id']:x for x in csv.DictReader((D/'world-cities-r01/urban-centers.tsv').open(),delimiter='\t')}
links={x['id']:x for p in ['road-corridors.json','sea-corridors.json'] for x in j(D/'world-transport-r01'/p)}
assert len(r)==len(P)==172 and set(P)=={x['country_id'] for x in r}
assert len(h)==len(hub)==356 and set(hub)=={x['hub_id'] for x in h}
assert all(x['population']==P[x['country_id']]['population'] and x['urban_population']==P[x['country_id']]['urban_population'] and x['existing_industry_direction']==t[x['country_id']]['initial_industry_direction'] and not x['actual_industry_established'] for x in r)
assert all(x['population']==int(hub[x['hub_id']]['catchment_urban_total']) and not x['factory_or_capacity_verified'] for x in h)
assert sorted(i for x in r for i in x['brand_candidate_ids'])==sorted(b)
expected={(x['id'],m) for x in s['brands'] if x['id'].startswith('G') and x['chain_id'] in [f'B{i:02}' for i in range(1,9)] for m in x['market_investigation_country_ids']}
assert len(paths)==len(expected)==72 and {(x['brand_org_id'],x['market_country_candidate']) for x in paths}==expected
n=0
for row in paths:
 assert row['source_hub_candidate']==b[row['brand_org_id']]['city_id'] and hub[row['destination_hub_candidate']]['country_id']==row['market_country_candidate']
 curr=row['source_hub_candidate']
 for leg in row['legs']:
  raw=links[leg['route_id']]
  assert curr==leg['from'] and {leg['from'],leg['to']}=={raw['from_hub'],raw['to_hub']} and leg['mode']==raw['mode'] and leg['length_km']==raw['length_km']
  expected=raw.get('crossed_territories') or [raw['from_country'],raw['to_country']]
  assert leg['jurisdictions']==(expected if leg['from']==raw['from_hub'] else expected[::-1])
  curr=leg['to'];n+=1
 assert curr==row['destination_hub_candidate'] and abs(sum(l['length_km'] for l in row['legs'])-row['length_km'])<.001
assert n==528
f=j(O/'industry-fixture-results.json');assert f['count']==f['passed']==31
result={'status':'independent saved candidate joins and synthetic tests, no runtime','countries':len(r),'hubs':len(h),'brands_preserved':len(b),'market_pairs':len(paths),'route_leg_refs_checked':n,'synthetic_checks_passed':f['passed'],'input_snapshot_sha256':hashlib.sha256((O/'input-candidate-snapshot.json').read_bytes()).hexdigest(),'actual_capacity_verified':False}
(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
