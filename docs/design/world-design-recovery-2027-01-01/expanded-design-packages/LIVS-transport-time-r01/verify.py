from pathlib import Path
import csv,json,gzip,math,heapq,collections,hashlib,statistics
from fractions import Fraction as F
P=Path(__file__).parent;S=P/'source'
def read(name):return list(csv.DictReader((P/name).open(encoding='utf-8'),delimiter='\t'))
def write(name,rows):
 with (P/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def gitblob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
expected={'Hstrict-network.json.gz':'9d71f5cfa912a942e2e228dcba1db37ea1eee563','air-link-candidates.json':'00c1f370cbbfacc04b7d648424bcaf4c25802174','transport-terminals.json':'6e7d4d39edf4b16ac4b6fdf22b569655e74fec95','transport-review.json':'4b258a64baeb1f793be52ee76874aa978f7b21fa'}
for n,v in expected.items():assert gitblob((S/n).read_bytes())==v
N=json.loads(gzip.open(S/'Hstrict-network.json.gz').read())
hubs={r['hub_id']:r for f in sorted(S.glob('hub-role-source-*.tsv')) for r in csv.DictReader(f.open(),delimiter='\t')}
countries={r['country_id']:r for f in sorted(S.glob('country-setting-*.tsv')) for r in csv.DictReader(f.open(),delimiter='\t')}
air=json.loads((S/'air-link-candidates.json').read_text());term={r['hub_id']:r for r in json.loads((S/'transport-terminals.json').read_text())}
assert len(hubs)==397 and len(countries)==177 and len(air)==240 and len(term)==356
assert all(not r['actual_air_service_or_runway_verified'] and not r['airspace_permission_verified'] for r in air)
assert all(not r['actual_facilities_verified'] for r in term.values())
def screen(e,g):return all(x['media_valid'] and (x['medium']=='sea' or x['max_grade_pct']<=g+1e-9) for x in e['parts'])
rbase=N['base_road_candidate_edges']+N['added_local_and_pilot_candidates']['historic']
roads=[e for e in rbase if screen(e,6)]
roads12=[e for e in rbase if screen(e,12)]
seas=[e for e in N['base_sea_candidate_edges'] if screen(e,6)]
seas12=[e for e in N['base_sea_candidate_edges'] if screen(e,12)]
rails=[e for e in N['base_rail_candidate_edges'] if screen(e,2.5)]
def components(edges):
 graph={k:set() for k in hubs}
 for a,b in edges:assert a in graph and b in graph;graph[a].add(b);graph[b].add(a)
 visited=set();sizes=[];groups={}
 for a in sorted(graph):
  if a in visited:continue
  q=[a];visited.add(a);group=[]
  for u in q:
   group.append(u)
   for v in sorted(graph[u]):
    if v not in visited:visited.add(v);q.append(v)
  sizes.append(len(group))
  for u in group:groups[u]=len(group)
 return sorted(sizes,reverse=True),groups
def pairs(e):return [(q['from'],q['to']) for q in e]
stats={};groupmaps={}
for k,e in [('road_6pct',roads),('road_12pct',roads12),('road_and_sea_geometry_6pct',roads+seas),('road_and_sea_geometry_12pct',roads12+seas12),('rail_2p5',rails)]:
 s,g=components(pairs(e));groupmaps[k]=g
 stats[k]={'edges':len(e),'largest_component':s[0],'components':len(s),'reachable_undirected_pairs':sum(x*(x-1)//2 for x in s),'component_sizes':s}
 if k!='rail_2p5':
  old=N['summary']['scenarios']['historic']['grade_graphs'][k]
  assert s==old['component_sizes'] and len(e)==old['candidate_edge_records'],k
assert len(rails)==N['summary']['scenarios']['historic']['rail_reference_geometry']['old_whole_reference_grade2p5_count']
ss,gg=components([(e['from_hub'],e['to_hub']) for e in air]);stats['air_geometric_reference']={'edges':len(air),'largest_component':ss[0],'components':len(ss),'reachable_undirected_pairs':sum(n*(n-1)//2 for n in ss),'component_sizes':ss};groupmaps['air_geometric_reference']=gg
def gc(lon,lat,lon2,lat2): 
 a,b,c,d=map(math.radians,[lon,lat,lon2,lat2]);v=math.sin((b-d)/2)**2+math.cos(b)*math.cos(d)*math.sin((a-c)/2)**2
 return 2500*math.asin(min(1,math.sqrt(max(0,v))))
loc={k:tuple(float(v[x]) for x in ('longitude','latitude')) for k,v in hubs.items()}
nearest=[]
for a in sorted(hubs):
 ds=sorted((gc(*loc[a],*loc[b]),b) for b in hubs if a!=b)
 km,b=ds[0];own=next(((d,u) for d,u in ds if hubs[u]['country_id']==hubs[a]['country_id']),None)
 nearest.append(dict(hub=a,country=hubs[a]['country_id'],longitude=loc[a][0],latitude=loc[a][1],nearest_any_hub=b,straight_km=round(km,6),nearest_in_country=own[1] if own else '',same_country_straight_km=round(own[0],6) if own else '',road6_component=groupmaps['road_6pct'][a],roadsea6_component=groupmaps['road_and_sea_geometry_6pct'][a],rail_component=groupmaps['rail_2p5'][a],air_candidate_component=groupmaps['air_geometric_reference'][a],status='geometric_candidate_not_local_service'))
write('397-hub-distance-and-access.tsv',nearest)
# Old airport access path length from old turn cells. No verified operating airport, access rights or build.
def cellcoord(cell):
 r,c=divmod(cell,3000);return ((c+.5)*360/3000-180,math.degrees(math.asin(1-2*(r+.5)/1500)))
def axis_path(turn):
 if not turn:return None
 out=[turn[0]]
 for a,b in zip(turn,turn[1:]):
  r,c=divmod(a,3000);rr,cc=divmod(b,3000)
  if c==cc:
   step=3000 if b>a else -3000
   out.extend(range(a+step,b+step,step))
  elif r==rr:
   d=(cc-c+1500)%3000-1500;step=1 if d>0 else -1
   out.extend(r*3000+(c+i*step)%3000 for i in range(1,abs(d)+1))
  else:return None
 return out
def access_km(hid):
 q=term.get(hid)
 if not q:return None
 path=axis_path(q.get('airport_connector_turn_cells',[]))
 if not path or path[0]!=q['cell'] or path[-1]!=q['airport_cell']:return None
 return sum(gc(*cellcoord(a),*cellcoord(b)) for a,b in zip(path,path[1:]))
# compile per-mode hypothetical costs. W waiting uses D short display duration, physical parts use 1x speed.
modes={m['id']:m for m in read('mode-inputs.tsv')}
def speed(n):return float(modes[n]['speed_kph'])
def calc_edge(e,n,D,slow):
 parts=e['parts'];land=sum(x['distance_km'] for x in parts if x['medium']=='land');sea=sum(x['distance_km'] for x in parts if x['medium']=='sea')
 physical=land*60/(speed(n)*slow) 
 if n=='sea':physical=sea*60/(speed(n)*slow)+land*60/(25*slow)
 handling=float(modes[n]['physical_access_or_handling_min_per_leg'])
 waitworld=float(modes[n]['world_wait_min_per_leg'])
 return physical+handling+waitworld*D/1440,physical,handling,waitworld,land+sea
def network(mode,D,slow):
 g=collections.defaultdict(list)
 def add(u,v,ident,c):
  g[u].append((v,ident,c));g[v].append((u,ident,c))
 if mode=='air':
  for e in air:
   km=e['great_circle_km'];physical=km*60/(600*slow);handling=12;wait=45
   add(e['from_hub'],e['to_hub'],e['id'],(physical+handling+wait*D/1440,physical,handling,wait,km))
 else:
  es=roads if mode in ('road_car','road_coach') else rails if mode in ('conventional_rail','highspeed_rail') else roads+seas
  for e in es:
   n='road_car' if mode=='road_ferry' and not any(x['medium']=='sea' for x in e['parts']) else 'sea' if mode=='road_ferry' else mode
   add(e['from'],e['to'],e['id'],calc_edge(e,n,D,slow))
 return g
def shortest(g,a,b):
 if a==b:return ([],[a],(0,0,0,0,0))
 dist={a:0};prev={};q=[(0,a)]
 while q:
  d,u=heapq.heappop(q)
  if d>dist[u]+1e-9:continue
  if u==b:break
  for v,id,c in g[u]:
   nd=d+c[0]
   if nd+1e-9<dist.get(v,1e30):dist[v]=nd;prev[v]=(u,id,c);heapq.heappush(q,(nd,v))
 if b not in dist:return None
 path=[];nodes=[b];v=b;total=[0.]*5
 while v!=a:
  u,id,c=prev[v];path.append(id);nodes.append(u);v=u
  for i,w in enumerate(c):total[i]+=w
 return path[::-1],nodes[::-1],total
ps=read('pairs.tsv')
modes2= ['road_car','road_coach','conventional_rail','highspeed_rail','road_ferry','air']
rates=[120,150,165,185,216,222,240]
rr=[]
for D in rates:
 for slow in [1.0,0.8]:
  for mode in modes2:
   graph=network(mode,D,slow)
   for pair in ps:
    a,b=pair['from'],pair['to'];assert a in hubs and b in hubs
    res=shortest(graph,a,b)
    gkm=gc(*loc[a],*loc[b])
    base=dict(pair=pair['id'],name=pair['label'],from_hub=a,to_hub=b,from_country=countries[hubs[a]['country_id']]['name_candidate'],to_country=countries[hubs[b]['country_id']]['name_candidate'],mode=mode,day_real_min=D,physical_speed_factor=slow,hub_great_circle_km=round(gkm,3))
    null=dict(candidate_path='',edges='',route_km='',motion_real_min='',terminal_and_access_real_min='',waiting_world_min='',waiting_real_min='',total_real_min='',world_elapsed_hours='',day_fraction='',status='no_path_in_this_candidate_graph')
    if res is None:rr.append({**base,**null});continue
    edges,ns,c=res
    total,phys,handling,wait,dist=c
    if mode=='air':
     aa,bb=access_km(a),access_km(b)
     if aa is None or bb is None:rr.append({**base,**null,'status':'air_endpoint_access_unverified'});continue
     handling+=(aa+bb)*60/(25*slow) # physical access, not operational claim
    elif mode in ('highspeed_rail','conventional_rail'):handling+=6  # explicitly hypothetical access per whole journey
    elif mode=='road_car':handling+=4 # per whole journey parking etc
    elif mode=='road_coach':handling+=6
    else:handling+=4
    waitreal=wait*D/1440;real=phys+handling+waitreal
    world=real*24/D
    assert abs(world-(phys+handling)*24/D-wait/60)<1e-8
    rr.append(dict(**base,candidate_path='>'.join(ns),edges=','.join(edges),route_km=round(dist,3),motion_real_min=round(phys,3),terminal_and_access_real_min=round(handling,3),waiting_world_min=round(wait,3),waiting_real_min=round(waitreal,3),total_real_min=round(real,3),world_elapsed_hours=round(world,3),day_fraction=round(real/D,6),status='geometry_and_hypothetical_time_only_not_operating'))
write('journey-time-comparison.tsv',rr)
# exact W133 existing P147 geometry comparisons only -- no hub assigned to this country.
p147=[]
for distance in (27.037,50.861,44.423,53.120):
 for D in rates:
  p147.append(dict(country='P147',distance_km=distance,day_real_min=D,assumed_average_kph=60,travel_real_min=round(distance,6),world_hours=round(distance*24/D,6),status='W133_geometric_crossborder_candidate_no_actual_route_or_permission'))
write('P147-transport-time-sensitivity.tsv',p147)
# daily commute and school accessibility inverse based on previous life timing (6:30 to 9:00, 10 min prep).
daily=[]
for D in rates:
 for m in read('daily-access.tsv'):
  mode=m['mode'];distance=float(m['distance_km']);access=float(m['physical_access_min']);other=float(m['physical_other_min']);wait=float(m['world_wait_min'])
  total=distance*60/speed(mode)+access+other+wait*D/1440
  wake6_30_plus=(10+total)*1440/D
  # route lengths from available post-preparation real minutes; fixed modeled walk/parking/wait assumptions.
  commute_budget=D*150/1440-10
  max_dist=max(0,commute_budget-access-other-wait*D/1440)*speed(mode)/60
  daily.append(dict(id=m['id'],name=m['label'],mode=mode,day_real_min=D,distance_km=distance,physical_real_min=round(total-wait*D/1440,4),wait_world_min=wait,elapsed_real_min=round(total,4),world_elapsed_min=round(total*1440/D,4),arrive_world_min_after_0630=round(wake6_30_plus,4),arrives_by_0900=wake6_30_plus<=150+1e-6,max_route_km_by_0900_given_access=round(max_dist,4),status='illustrative_local_route_not_existing_facility'))
write('commute-access-inverse.tsv',daily)
# school earlier 06:30 ->08:00, six minutes prep, compare walk distance; margin 10 world minutes optional.
school=[]
for D in rates:
 for margin in (0,10,15):
  real_budget=(90-margin)*D/1440-6
  school.append(dict(day_real_min=D,buffer_world_min=margin,available_walk_real_min=round(real_budget,6),walk_radius_path_km=round(max(0,real_budget)*4.5/60,6),status='illustrative_path_not_straight_line_catchment'))
write('school-walk-inverse.tsv',school)
assert len(rr)==len(ps)*len(rates)*2*len(modes2)
assert len(daily)==len(read('daily-access.tsv'))*len(rates)
q=[r for r in daily if r['day_real_min']==185]
assert next(r for r in q if r['id']=='D10')['arrives_by_0900'] and not next(r for r in q if r['id']=='D11')['arrives_by_0900']
allpairs=397*396//2
near=[r['straight_km'] for r in nearest]
audit={'coordinates_397':len(hubs),'country_count':len(countries),'source_blobs_exact':len(expected),'historic_screen_graphs_reproduced':4,'rail_screen_count':len(rails),'nearest_any_hub_median_km':statistics.median(near),'nearest_any_hub_lt_5km':sum(x<5 for x in near),'nearest_any_hub_lt_20km':sum(x<20 for x in near),'possible_hub_pairs':allpairs,'candidate_graphs':stats,'journey_cases':len(rr),'commute_cases':len(daily),'actual_infrastructure_verified':0,'actual_services_verified':0,'production_authorization':False,'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(S.iterdir())}}
(P/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print('data',len(rr),len(daily),'nearest median',statistics.median(near),'under5',sum(x<5 for x in near))
for k,v in stats.items():print(k,{a:b for a,b in v.items() if a!='component_sizes'})
