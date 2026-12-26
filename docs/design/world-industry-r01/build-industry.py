import csv,json,math,heapq,hashlib,sys
from pathlib import Path
from collections import Counter,defaultdict
D=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent.parent
O=Path(__file__).parent
def read(p):return json.loads((D/p).read_text())
def save(n,o):(O/n).write_text(json.dumps(o,ensure_ascii=False,separators=(',',':'))+'\n')
S=json.loads((O/'input-candidate-snapshot.json').read_text())
tech={x['id']:x for x in S['tech']}; eco={x['country_id']:x for x in S['economy']}; util={x['hub_id']:x for x in S['utilities']}
land={x['country_id']:x for x in read('world-land-use-r01/country-land-use-candidates.json')}
food={x['country_id']:x for x in read('world-food-r01/country-food-candidates.json')}
history=read('world-history-r01/history-review.json')
hist={x['region_id']:x['modern_direction'] for x in history['regions']}
nodes=read('world-civilization-r01/civilization-review.json')['nodes']
hubs=list(csv.DictReader((D/'world-cities-r01/urban-centers.tsv').open(),delimiter='\t')); H={x['hub_id']:x for x in hubs}
roads=read('world-transport-r01/road-corridors.json');sea=read('world-transport-r01/sea-corridors.json')
adj=defaultdict(list); edges={}
for x in roads+sea:
 a,b=x['from_hub'],x['to_hub'];i=x['id'];edges[i]=x
 adj[a].append((b,x['length_km'],i));adj[b].append((a,x['length_km'],i))
def dist(lon,lat,L,P):
 a,b,c,d=map(math.radians,[lon,lat,L,P]);return 2500*math.asin(math.sqrt(min(1,math.sin((b-d)/2)**2+math.cos(b)*math.cos(d)*math.sin((a-c)/2)**2)))
def nearest(h):
 lon,lat=float(h['longitude']),float(h['latitude']);return min(nodes,key=lambda n:dist(lon,lat,*n['lon_lat']))
def route(a,b):
 q=[(0,a)];seen={a:0};prev={}
 while q:
  dis,x=heapq.heappop(q)
  if dis!=seen[x]:continue
  if x==b:break
  for y,d,e in adj[x]:
   if dis+d<seen.get(y,float('inf')):
    seen[y]=dis+d;prev[y]=(x,e);heapq.heappush(q,(dis+d,y))
 if b not in seen:return None
 legs=[];x=b
 while x!=a:
  p,e=prev[x];r=edges[e]
  crossed=r.get('crossed_territories') or [r['from_country'],r['to_country']]
  legs.append({'from':p,'to':x,'route_id':e,'length_km':r['length_km'],'mode':r['mode'],'jurisdictions':crossed if p==r['from_hub'] else crossed[::-1]});x=p
 return dict(length_km=round(seen[b],3),legs=legs[::-1],actual_freight_route_verified=False)
# All 8 existing WORLD74 chains plus material and repair stages, no new brands.
sectors={
 'B01':('電子・通信機器','部材/半製品→基板・筐体→組立→検査→販売','電子|精密|通信|デジタル|IT'),
 'B02':('車両・交通機器','素材→部品→車体・車両組立→整備','鉄道|機械|造船|交通機器|車両'),
 'B03':('食品・飲料','農漁業→選別→加工→包装→保存・配送','農業|農漁|農産|食品|漁業|農林'),
 'B04':('衣料・繊維','繊維→生地→縫製→検品→販売','繊維|衣料|工芸'),
 'B05':('家具・建材・家電','木材/金属等→部材→組立→施工・修理','木材|建築|建材|家具|家電|森林管理'),
 'B06':('医療・生活補助','適合材料/部品→製造→品質確認→提供','医薬|医療'),
 'B07':('電力・水設備','素材・部品→設備組立→設置→保守','電力|エネルギー|水管理|水利|配管'),
 'B08':('創作・情報・音響','技能・道具→制作→権利・配信/物品生産','創作|映像|メディア|楽器'),
 'M01':('基礎素材・資源調査','調査→権利・環境→採取/回収→精製','素材|鉱物|地質|資源調査'),
 'R01':('修理・再資源化','回収→診断→交換・再製造→再流通','修理|製造|工業|産業')}
brands=defaultdict(list)
for b in S['brands']:brands[b['country_id']].append(b)
assert len(S['brands'])==224 and len(tech)==len(eco)==len(land)==len(food)==172 and len(hubs)==len(util)==356
assert set(tech)==set(eco)==set(land)==set(food)
rows=[]; hrows=[]
import re
for cid,t in tech.items():
 l=land[cid];f=food[cid];e=eco[cid];bs=brands[cid]
 selected={k for k,(_,_,kw) in sectors.items() if re.search(kw,t['initial_industry_direction'])}
 selected|={b['chain_id'] for b in bs if b['chain_id'] in sectors}
 selected|={'R01'} # repair survey is a universal life need, not factory
 locations=[h for h in hubs if h['country_id']==cid]
 # Prior skill/capital are W77 hypotheses, not observed productivity or employment.
 maxpop=max(int(h['catchment_urban_total']) for h in locations)
 hloc=[]
 for h in locations:
  hid=h['hub_id'];u=util[hid];n=nearest(h);p=int(h['catchment_urban_total']); flags=u['local_flags']
  row={'hub_id':hid,'country_id':cid,'population':p,'country_population':l['population'],'history_context_nearest':n['id'],'history_context_direction':hist[n['id']],'history_distance_km':round(dist(float(h['longitude']),float(h['latitude']),*n['lon_lat']),1),'country_industry_direction':t['initial_industry_direction'],'skill_prior':e['training'],'capital_prior':e['capital'],'utility_survey':u['service_architecture'],'water_survey':u['water_source_direction'],'utility_prior':e['utilities'],'transport_corridors':len(adj[hid]),'transport_road':sum(edges[x[2]]['mode']=='road' for x in adj[hid]),'transport_sea':sum(edges[x[2]]['mode']=='sea' for x in adj[hid]),'coastal_context':flags['coast_near'],'country_nonforest_food_candidate_km2':round(l['areas_km2']['nonforest_crop']+l['areas_km2']['nonforest_pasture'],3),'country_forest_context_only_cells':f['forest_context_survey_only_cells'],'mineral_source_verified':False,'factory_or_capacity_verified':False}
  # Rank survey locations only by relative demand and available corridor count; history and resource evidence remain separate, unresolved gate.
  row['survey_score']=round(.40*p/maxpop+.25*min(len(adj[hid]),8)/8+.15*e['training']+.10*e['capital']+.10*e['utilities'],5)
  hrows.append(row);hloc.append(row)
 best=max(hloc,key=lambda h:(h['survey_score'],h['hub_id']))
 rows.append({'country_id':cid,'country_ja':l['country_ja'],'population':l['population'],'urban_population':l['urban_population'],'existing_industry_direction':t['initial_industry_direction'],'priority_tech_ids':t['priority_tech_ids'],'sector_survey_ids':sorted(selected),'survey_hub_id':best['hub_id'],'historic_context_nearest':best['history_context_nearest'],'resource_review':{'nonforest_food_candidate_km2':best['country_nonforest_food_candidate_km2'],'forest_context_survey_only_cells':best['country_forest_context_only_cells'],'mineral_and_energy_source':'unverified: W65 full source grids missing'},'skill_capital_prior':e,'brand_candidate_ids':[b['id'] for b in bs],'all_life_basics_available':False,'actual_industry_established':False,'actual_supply_contracts_verified':False})
assert sum(r['population'] for r in rows)==500000000 and sum(r['population'] for r in hrows)==350000000
assert sum(len(r['brand_candidate_ids']) for r in rows)==224
assert len({r['hub_id'] for r in hrows})==356
# Corporate origin anchor is an office candidate, not a factory. Market survey legs preserve prior W78 market directions.
route_rows=[]
primary={v['id']:v['primary_hub'] for v in json.loads((O/'tech-primary-input.json').read_text())}
for b in S['brands']:
 if not b['id'].startswith('G') or b['chain_id'] not in {f'B{i:02}' for i in range(1,9)}:continue
 for m in b['market_investigation_country_ids']:
  a=b['city_id'];z=primary[m];path=route(a,z)
  assert path is not None
  assert not path['legs'] or path['legs'][0]['from']==a and path['legs'][-1]['to']==z
  for prev,nxt in zip(path['legs'],path['legs'][1:]):assert prev['to']==nxt['from']
  route_rows.append({'brand_org_id':b['id'],'chain_id':b['chain_id'],'source_hub_candidate':a,'market_country_candidate':m,'destination_hub_candidate':z,**path})
assert len(rows)==172 and len(route_rows)>0
save('country-industry-review-candidates.json',rows);save('hub-industry-surveys.json',hrows);save('market-route-surveys.json',route_rows)
review={'status':'design-only evidence join, not establishments/supply','country_count':len(rows),'hub_count':len(hrows),'population':sum(r['population'] for r in rows),'urban_population':sum(r['population'] for r in hrows),'brand_candidates_preserved':224,'sector_counts_nonexclusive':Counter(x for r in rows for x in r['sector_survey_ids']),'sectors':sectors,'route_surveys':len(route_rows),'route_leg_references':sum(len(x['legs']) for x in route_rows),'cross_jurisdiction_leg_references':sum(len(set(l['jurisdictions']))>1 for x in route_rows for l in x['legs']),'actual_factories':0,'actual_trade_routes':0,'actual_extraction_sites':0,'missing_source_layers':'W65 full mineral/geology, water, climate, soil, potential forest and actual capacity data not recovered; no ore/wood/source presumed','inputs_sha256':{str(p):hashlib.sha256((D/p).read_bytes()).hexdigest() for p in ['world-land-use-r01/country-land-use-candidates.json','world-food-r01/country-food-candidates.json','world-history-r01/history-review.json','world-civilization-r01/civilization-review.json','world-cities-r01/urban-centers.tsv','world-transport-r01/road-corridors.json','world-transport-r01/sea-corridors.json']}}
save('industry-review.json',review)
print(review)
