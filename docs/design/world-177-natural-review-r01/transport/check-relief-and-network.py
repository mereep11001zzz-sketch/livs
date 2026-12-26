"""Fixed C terrain and candidate graph; no rights or capacity. python check-relief-and-network.py SOURCE OUTPUT"""
import json,pathlib,sys,numpy as np,heapq,hashlib
from collections import defaultdict
src=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);j=json.load(open(out/'routes-all22.json'));w=np.load(src/'elevation-candidate.npz');z=w['height_m'].copy();p=np.load(src/'island-patch.npz');r0,r1,c0,c1=p['crop'];z[r0:r1,c0:c1]=p['height_m'];p=np.load(src/'terrain-C-patch.npz');z[p['rows'],p['cols']]=p['height_m']
def edgekm(c):
 r,col=np.divmod(np.array(c),3000);la=np.arcsin(1-2*(r+.5)/1500);lo=np.deg2rad((col+.5)*.12-180)
 return 2500*np.arcsin(np.sqrt(np.sin(np.diff(la)/2)**2+np.cos(la[:-1])*np.cos(la[1:])*np.sin(np.diff(lo)/2)**2))
def land(x):
 v=z.ravel()[x['cells']].astype(float);assert (v>0).all()
 g=abs(np.diff(v))/(10*edgekm(x['cells']))
 return {'candidate_height_range_m':[int(v.min()),int(v.max())],'max_coarse_cell_grade_pct':round(float(g.max()),3) if len(g) else None,'edges_above_6pct':int((g>6).sum())}
def sea(x):
 d=-z.ravel()[x['sea']['cells']].astype(float);assert (d>0).all() and not (d==32768).any()
 return {'candidate_depth_minmax_m':[int(d.min()),int(d.max())],'from_land':land(x['from_access']),'to_land':land(x['to_access'])}
# Continuous-path checks above are separate from multi-hop connection graph.
r=j['candidate_routes'];diagn={}
for x in r:
 diagn[x['route_id']]={k:sea(x[k]) if x[k] else None for k in ('old_port_reroute','same_owner_shore_replacement','best_shortlisted_shore_replacement')}
 diagn[x['route_id']]['direct_land_candidate']=land(x['direct_land_candidate']) if x['direct_land_candidate'] else None
def load(p):return json.load(open(src/p))
bad={x['route_id'] for x in r};a=defaultdict(list)
def add(u,v,dist,id,mode):
 a[u].append((v,dist,id,mode));a[v].append((u,dist,id,mode))
for file in ('road-corridors.json','sea-corridors.json'):
 for e in load(file):
  if e['id'] not in bad:add(e['from_hub'],e['to_hub'],e['length_km'],e['id'],e['mode'])
for x in r:
 u,v=x['from_hub'],x['to_hub']
 if x['best_shortlisted_shore_replacement']:add(u,v,x['best_shortlisted_shore_replacement']['total_candidate_distance_km'],x['route_id']+'-W108-S','coastal_replacement')
 if x['direct_land_candidate']:add(u,v,x['direct_land_candidate']['distance_km'],x['route_id']+'-W108-L','land_transfer')
# W107 already evidenced land priorities, new hub P124 separately included.
priority=load('routes.json')
for x in priority['candidate_routes']:
 t=x['land_candidates']['any_border'];add(x['hub_id'],t['target'],t['distance_km'],x['hub_id']+'-W107-L','land_transfer')
def itinerary(u,v,exclude):
 q=[(0,u)];dd={u:0};pr={}
 while q:
  d,k=heapq.heappop(q)
  if k==v:break
  if d!=dd[k]:continue
  for z,w,id,m in a[k]:
   if id.startswith(exclude+'-W108'):continue
   nd=d+w
   if nd<dd.get(z,float('inf')):dd[z]=nd;pr[z]=(k,w,id,m);heapq.heappush(q,(nd,z))
 if v not in dd:return None
 p=[];k=v
 while k!=u:
  z,w,id,m=pr[k];p.append({'from':z,'to':k,'distance_km':w,'route_id':id,'mode':m});k=z
 return {'distance_sum_km':round(dd[v],3),'legs':p[::-1],'scope':'existing/new candidate graph only; transfers, scheduling, rights, actual infrastructure unknown'}
multi={x['route_id']:itinerary(x['from_hub'],x['to_hub'],x['route_id']) for x in r}
assert all(x is not None for x in multi.values())
json.dump({'fixed_terrain_C':{'height_sha256':hashlib.sha256(z.tobytes()).hexdigest(),'patch_sha256':hashlib.sha256((src/'terrain-C-patch.npz').read_bytes()).hexdigest()},'relief':diagn,'multihop_candidate_graph_without_current_direct_replacements':multi,'scope':'No actual grade, depth, port viability or transfer capacity; graph sum omits prior port-access and station costs.'},open(out/'relief-and-network.json','w'),indent=2)
print('SEA-0162',multi['SEA-0162'])
print('checked all candidate itineraries',len(multi))
