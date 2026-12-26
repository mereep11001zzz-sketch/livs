from pathlib import Path
import json,hashlib,math,heapq,collections,copy
P=Path(__file__).resolve().parent.parent
def read(f):return json.loads((P/f).read_text())
def sha(f):return hashlib.sha256((P/f).read_bytes()).hexdigest()
mf='w123-common/pilot-manifest.json'; tf='w123-terrain/pilot-network.json'; df='w123-demand/pilot-demand.json'
m={r['hub_id']:r for r in read(mf)['pilots']};t={r['hub_id']:r for r in read(tf)['pilots']};d={r['hub_id']:r for r in read(df)['pilots']}
assert set(m)==set(t)==set(d) and len(m)==6
def data_check(m,t,d):
 assert m['old_anchor_cell_id']==t['center_native_cell_id']==d['anchor_cell_id']
 assert m['old_anchor_urban']==t['old_population_urban']==d['native_urban_resident_count']==sum(d['residents_by_zone'].values())
 assert m['old_anchor_rural_excluded']==t['old_population_rural']==d['native_rural_resident_count_excluded_unchanged']
 assert d['city_history'] is None and d['city_name'] is None
 assert d['alt_candidate_cell_id']==m['alt_candidate_cell_id'] and d['alt_candidate_urban_excluded_unchanged']==m['alt_candidate_urban_not_in_pilot']
 nodes={x['id']:x for x in t['nodes']};assert len(nodes)==len(t['nodes'])
 assert set(d['residents_by_zone'])==set(t['residential'])
 assert set(d['facilities'])==set(t['facilities'])
 assert all(k in nodes for k in list(d['residents_by_zone'])+list(d['facilities']))
 ids=set(); pairs=collections.defaultdict(list)
 for q in d['trips']:
  assert q['trip_id'] not in ids and q['origin'] in nodes and q['destination'] in nodes and type(q['persons']) is int and q['persons']>0
  ids.add(q['trip_id']);pairs[q['cohort_id']].append(q)
 for a in pairs.values():
  assert len(a)==2; o=next(q for q in a if q['direction']=='outbound');r=next(q for q in a if q['direction']=='return')
  assert o['origin']==r['destination'] and o['destination']==r['origin'] and o['persons']==r['persons'] and 0<=o['departure_hour']<r['departure_hour']<=23
 for zone,n in d['residents_by_zone'].items():
  assert sum(q['persons'] for q in d['trips'] if q['origin']==zone and q['direction']=='outbound')+d['base_activity_ledger']['groups_by_zone'][zone]['never_departed']==n
 for e in t['edges']:
  assert e['from'] in nodes and e['to'] in nodes and e['from']!=e['to'] and e['horizontal_length_m']>0
  for v,k in [('Hstrict',''),('K5','_K5')]:
   for mode,cap in [('walk',12),('road',6),('bus',6)]:
    if e[mode+k+'_ok']:
     z1=nodes[e['from']];z2=nodes[e['to']];assert z1['valid_land_territory_catchment'] and z2['valid_land_territory_catchment']
     assert e['max_grade_'+v+'_pct']<=cap+1e-7
 return nodes,pairs
def dijkstra(a,start):
 dist={start:0};q=[(0,start)]
 while q:
  cost,n=heapq.heappop(q)
  if cost>dist[n]+1e-9:continue
  for j,w in a[n]:
   new=cost+w
   if new<dist.get(j,math.inf)-1e-9:dist[j]=new;heapq.heappush(q,(new,j))
 return dist
rows=[]
for i in m:
 nodes,pairs=data_check(m[i],t[i],d[i]); record={'hub_id':i,'urban':m[i]['old_anchor_urban'],'requested_person_legs':sum(q['persons'] for q in d[i]['trips']),'requested_unique_episode_people':sum(q['persons'] for q in d[i]['trips'] if q['direction']=='outbound'),'scenarios':{}}
 for v,k in [('K5','_K5'),('Hstrict','')]:
  for mode in ['walk','road','bus']:
   a=collections.defaultdict(list)
   for e in t[i]['edges']:
    if e[mode+k+'_ok']:
     w=e['length_m'] if v=='Hstrict' else e['length_K5_m']
     a[e['from']].append((e['to'],w));a[e['to']].append((e['from'],w))
   dist={start:dijkstra(a,start) for start in set(d[i]['residents_by_zone'])|set(d[i]['facilities'])|{'HISTORIC'}}
   ok=0;km=0;unserved=collections.Counter()
   role_paths={}
   for q in d[i]['trips']:
    r=dist[q['origin']].get(q['destination'])
    if r is not None:ok+=q['persons'];km+=r/1000*q['persons']
    else:unserved[q['destination'] if q['direction']=='outbound' else q['origin']]+=q['persons']
   for zone in d[i]['residents_by_zone']:
    role_paths[zone]={r:dist[zone].get(r) for r in d[i]['facilities']}
   al=t[i]['alternate_service']
   record['scenarios'][v+'_'+mode]={'reachable_person_legs':ok,'unreachable_person_legs':record['requested_person_legs']-ok,'reachable_person_km':km,'unreachable_person_legs_by_activity':dict(unserved),'shortest_path_m_by_origin_role':role_paths,'ground_ALT_distance_m':dist['HISTORIC'].get(al['node_id']) if al else None}
 rows.append(record)
# Strict no-route audit, independent Dijkstra. Mutations of copies verify actual invariant checks.
neg=[];i='N21-U05'
for label in ['alter_original_count','add_ALT_people','missing_return','duplicate_trip','disallowed_slope','foreign_node']:
 mt,tt,dd=copy.deepcopy(m[i]),copy.deepcopy(t[i]),copy.deepcopy(d[i])
 if label=='alter_original_count':dd['native_urban_resident_count']+=1
 if label=='add_ALT_people':dd['residents_by_zone']['R1']+=961
 if label=='missing_return':dd['trips'].pop()
 if label=='duplicate_trip':dd['trips'].append(dd['trips'][0])
 if label=='disallowed_slope':e=next(x for x in tt['edges'] if x['max_grade_Hstrict_pct']>12);e['walk_ok']=True
 if label=='foreign_node':dd['trips'][0]['destination']='not_present'
 try:data_check(mt,tt,dd);bad=False
 except (AssertionError,KeyError,StopIteration):bad=True
 neg.append({'case':label,'rejected':bad})
assert all(x['rejected'] for x in neg)
scenarios=rows[0]['scenarios'].keys();summ={s:{k:sum(r['scenarios'][s][k] for r in rows) for k in ['reachable_person_legs','unreachable_person_legs','reachable_person_km']} for s in scenarios}
out={'scope':'Independent shortest-path geometry upper bound only; no capacity, real movement, opening time, construction or whole catchment claim. Legs are not people; TRANSIT station not external trip.','source_sha256':{f:sha(f) for f in [mf,tf,df]},'pilots':rows,'summary':summ,'residents':sum(r['urban'] for r in rows),'requested_person_legs':sum(r['requested_person_legs'] for r in rows),'unique_episode_people':sum(r['requested_unique_episode_people'] for r in rows),'negative_tests':neg}
(P/'w123-common/independent-mobility-audit.json').write_text(json.dumps(out,indent=1)+'\n'); print(json.dumps({'summary':summ,'residents':out['residents'],'requested_person_legs':out['requested_person_legs'],'negative_tests':neg},indent=2))
