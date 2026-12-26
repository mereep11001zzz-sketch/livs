"""W85: coarse geographic corridor candidates; never infrastructure or usable routes."""
import csv,json,math,collections
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra, minimum_spanning_tree
from scipy.ndimage import minimum_filter,maximum_filter
D=Path(__file__).resolve().parent
def put(n,x):(D/n).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def read(p):return json.loads((D.parent/p).read_text())
atlas=read('world-borders-r01/atlas-review.json')['id_grid_index']
territory=np.load(D.parent/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
e=np.load(D.parent/'world-elevation-r01/elevation-candidate.npz')
h=e['height_m'].astype(float);land=e['landmask'].astype(bool);ocean=e['oceanmask'].astype(bool)
w=np.load(D.parent/'world-resources-r01/resources-candidate.npz')['water_overlay']>0
patch=np.load(D.parent/'world-minashiro-r01/island-patch.npz');nat=np.load(D.parent/'world-minashiro-r01/nature-patch.npz')
y0,y1,x0,x1=patch['crop'];sl=(slice(y0,y1),slice(x0,x1))
land[sl]=patch['landmask'];ocean[sl]=patch['oceanmask'];h[sl]=patch['height_m'];w[sl]=nat['water_overlay']>0
valid=(territory>0)&(territory<173)&land
H,W=territory.shape;R=1250;STEP=5
ys=np.arange(2,H,STEP);xs=np.arange(2,W,STEP);NY,NX=len(ys),len(xs)
Y,X=np.meshgrid(ys,xs,indexing='ij')
grididx=np.arange(NY*NX).reshape(NY,NX)
lat=np.arcsin(1-(np.arange(H)+.5)*2/H);delta_lon=2*np.pi/W
def segment_dist(p,q):
 y,x=p;z,t=q;dl=(t-x)*delta_lon
 return 2*R*math.asin(min(1,math.sqrt(math.sin((lat[z]-lat[y])/2)**2+math.cos(lat[y])*math.cos(lat[z])*math.sin(dl/2)**2)))
def coord(pt):
 y,x=pt;return [round((x+.5)*360/W-180,6),round(math.degrees(lat[y]),6)]
def graph(mask,is_land):
 edges=[];ends=[];values=[]
 for orient in ['h','v']:
  if orient=='h':
   ok=np.ones((NY,NX),bool)
   for k in range(STEP+1):ok &= mask[Y,(X+k)%W]
   u=grididx[ok];v=np.roll(grididx,-1,axis=1)[ok];yy=Y[ok];xx=X[ok];zz=yy;tt=(xx+STEP)%W
   length=2*R*np.arcsin(np.minimum(1,np.cos(lat[yy])*np.sin(STEP*delta_lon/2)))
  else:
   Y0=Y[:-1];X0=X[:-1];ok=np.ones(Y0.shape,bool)
   for k in range(STEP+1):ok &= mask[Y0+k,X0]
   u=grididx[:-1][ok];v=grididx[1:][ok];yy=Y0[ok];xx=X0[ok];zz=yy+STEP;tt=xx
   length=R*np.abs(lat[zz]-lat[yy])
  weight=length.copy()
  if is_land:
   sh=[];wet=[]
   for k in range(STEP+1):
    sh.append(h[yy+(k if orient=='v' else 0),(xx+(k if orient=='h' else 0))%W])
    wet.append(w[yy+(k if orient=='v' else 0),(xx+(k if orient=='h' else 0))%W])
   range_h=np.max(sh,axis=0)-np.min(sh,axis=0)
   grade=range_h/(1000*np.maximum(length,.01))
   weight*=1+8*grade+np.maximum(0,np.max(sh,axis=0)-1000)/3000+1.0*np.any(wet,axis=0)
   # Route existing cell boundaries add a modest approval review penalty, not open crossings.
   weight+=np.where(territory[yy,xx]!=territory[zz,tt],5,0)
  edges.extend([u,v]);ends.extend([v,u]);values.extend([weight,weight])
 g=coo_matrix((np.concatenate(values),(np.concatenate(edges),np.concatenate(ends))),shape=(NY*NX,NY*NX)).tocsr()
 return g
road=graph(valid,True);sea=graph(ocean,False)
print('graphs',road.nnz,sea.nnz,flush=True)
def neighbors(y,x):
 for z,t in [(y-1,x),(y+1,x),(y,(x-1)%W),(y,(x+1)%W)]:
  if 0<=z<H:yield z,t
def gn(y,x):
 if (y-2)%STEP==0 and (x-2)%STEP==0:return ((y-2)//STEP)*NX+(x-2)//STEP
 return None
def gridpt(n): return (int(ys[n//NX]),int(xs[n%NX]))
def bfs(start,mask,goal,limit=20,country=None):
 # local exact 4-neighbor search, no cross-border airport/port connector if country specified
 if not mask[start]:return None
 q=collections.deque([(start,0)]);prev={start:None}
 while q:
  p,d=q.popleft()
  ans=goal(p)
  if ans is not None:
   path=[];t=p
   while t is not None:path.append(t);t=prev[t]
   return ans,path[::-1]
  if d==limit:continue
  for t in neighbors(*p):
   if t not in prev and mask[t] and (country is None or territory[t]==country):
    prev[t]=p;q.append((t,d+1))
 return None
def graph_goal(g):
 def goal(p):
  n=gn(*p)
  return n if n is not None and g.indptr[n+1]>g.indptr[n] else None
 return goal
hubs=list(csv.DictReader(open(D.parent/'world-cities-r01/urban-centers.tsv'),delimiter='\t'))
dem={x['country_id']:x for x in csv.DictReader(open(D.parent/'world-business-generation-r01/national-demand-envelopes.tsv'),delimiter='\t')}
term=[];road_conn={};sea_conn={};port_land={};airport={}
# Airport suitability is only coarse relief and dry land proxy, not actual runway or airfield.
dry=valid&~w
relief=maximum_filter(h,size=3,mode='nearest')-minimum_filter(h,size=3,mode='nearest')
possible_air=minimum_filter(dry.astype(np.uint8),size=3,mode='nearest').astype(bool)&(relief<=150)&(h<3000)
for i,s in enumerate(hubs):
 p=divmod(int(s['cell_id']),W);cid=s['country_id'];ci=atlas.index(cid)
 assert territory[p]==ci and valid[p],(s['hub_id'],p)
 res=bfs(p,valid,graph_goal(road),18,country=ci)
 if res:road_conn[i]=res
 # Coast/port local search first reaches shore, then verifies ocean connector; no actual harbor depth or berth.
 if s['coastal_context']=='True':
  def shore(t):
   for a in neighbors(*t):
    if ocean[a]:
     q=bfs(a,ocean,graph_goal(sea),16)
     if q:return (a,q)
   return None
  sr=bfs(p,valid,shore,14,country=ci)
  if sr:
   ((coast,sr2),lp)=sr;sea_conn[i]=sr2;port_land[i]=lp
 if s['primary']=='True' or int(s['center_population'])>=30000:
  ar=bfs(p,valid,lambda t:t if possible_air[t] else None,16,country=ci)
  if ar:airport[i]=ar
 row={'hub_id':s['hub_id'],'country_id':cid,'name_ja':s['name_ja'],'cell':int(s['cell_id']),'coord':coord(p),'center_population_candidate':int(s['center_population']),'catchment_urban_candidate':int(s['catchment_urban_total']),'local_transit_demand_proxy':round(int(dem[cid]['transit'])*int(s['catchment_urban_total'])/max(1,int(dem[cid]['urban_population']))),'food_logistics_proxy':round((int(dem[cid]['grocery'])+int(dem[cid]['diner']))*int(s['catchment_urban_total'])/max(1,int(dem[cid]['urban_population']))),'land_connector_found':bool(res),'port_shore_connector_found':i in sea_conn,'airport_relief_candidate_found':i in airport,'actual_facilities_verified':False}
 if i in sea_conn:row['port_land_cell']=int(port_land[i][-1][0]*W+port_land[i][-1][1]);row['port_ocean_cell']=int(sea_conn[i][1][0][0]*W+sea_conn[i][1][0][1])
 if i in airport:row['airport_cell']=int(airport[i][0][0]*W+airport[i][0][1])
 term.append(row)
print('connectors',len(road_conn),len(sea_conn),len(airport),flush=True)
# Limit sea and air terminals: one strongest coastal hub per country + every Minashiro port candidate;
# sea islands use additional terminal candidates if country otherwise has no mainland connection.
def chosen_by_country(conns,extras=()):
 groups=collections.defaultdict(list)
 for i in conns:groups[term[i]['country_id']].append(i)
 selected={max(v,key=lambda i:(term[i]['catchment_urban_candidate'],-i)) for v in groups.values()}
 selected.update(i for i in extras if i in conns)
 return sorted(selected)
sea_sel=chosen_by_country(sea_conn,[i for i in sea_conn if term[i]['country_id']=='N08'])
air_sel=chosen_by_country(airport)
# Exact grid path, compact turning vertices. Every segment reconstructed to validate.
def simplify(path):
 if not path:return []
 ans=[path[0]];last=None
 for p,q in zip(path,path[1:]):
  dy=q[0]-p[0];dx=(q[1]-p[1]+W//2)%W-W//2
  now=(dy,dx)
  assert (abs(dx)+abs(dy))==1
  if last is not None and now!=last:ans.append(p)
  last=now
 if ans[-1]!=path[-1]:ans.append(path[-1])
 return [int(y*W+x) for y,x in ans]
def expand(p,q):
 dy=q[0]-p[0];dx=(q[1]-p[1]+W//2)%W-W//2
 assert dy==0 or dx==0
 n=abs(dy)+abs(dx)
 return [(p[0]+k*(int(np.sign(dy))), (p[1]+k*int(np.sign(dx)))%W) for k in range(n+1)]
def unify(parts):
 out=[]
 for p in parts:
  if not p:continue
  if out:assert out[-1]==p[0],(out[-1],p[0]);out.extend(p[1:])
  else:out.extend(p)
 return out
def routepath(pred,src,dest):
 rev=[dest]
 while rev[-1]!=src:
  x=int(pred[rev[-1]])
  if x<0:raise RuntimeError('disconnected')
  rev.append(x)
 path=[gridpt(n) for n in rev[::-1]]
 return unify([expand(p,q) for p,q in zip(path,path[1:])]) if len(path)>1 else path
def summarize(path,mode):
 mask=valid if mode=='road' else ocean
 assert all(mask[p] for p in path)
 length=sum(segment_dist(p,q) for p,q in zip(path,path[1:]))
 result={'mode':mode,'path_turn_cells':simplify(path),'length_km':round(length,3),'cell_count':len(path),'full_cell_medium_check':True,'actual_route_verified':False}
 if mode=='road':
  segs=[segment_dist(p,q) for p,q in zip(path,path[1:])]
  slopes=[abs(h[q]-h[p])/(1000*max(s,.00001)) for p,q,s in zip(path,path[1:],segs)]
  seq=[]
  for p in path:
   c=atlas[territory[p]]
   if not seq or c!=seq[-1]:seq.append(c)
  result.update(max_coarse_edge_grade_pct=round(100*max(slopes,default=0),3),water_overlay_cells=sum(bool(w[p]) for p in path),crossed_territories=list(dict.fromkeys(seq)),border_transitions=len(seq)-1)
 return result
def select_links(dm,sel,k=2):
 n=len(sel);edges=set()
 # weighted nearest links, and spanning forest. Diagonal zeros can include shared coarse grid node: connectors still distinct.
 m=dm.copy();np.fill_diagonal(m,np.inf)
 for i in range(n):
  for j in sorted((j for j in range(n) if np.isfinite(m[i,j])),key=lambda j:(m[i,j],j))[:k]:
   edges.add(tuple(sorted((i,j))))
 finite=np.isfinite(m);weights=np.where(finite,np.maximum(m,.00001),0)
 mst=minimum_spanning_tree(coo_matrix(weights).tocsr()).tocoo()
 edges.update(tuple(sorted((int(i),int(j)))) for i,j in zip(mst.row,mst.col))
 return sorted(edges)
def routes(g,conns,sel,mode):
 nodes=[conns[i][0] for i in sel];dist,pred=dijkstra(g,directed=False,indices=nodes,return_predecessors=True)
 dm=dist[:,nodes];edges=set(select_links(dm,sel,k=2))
 if mode=='road':
  for i,s in enumerate(sel):
   same=[j for j,t in enumerate(sel) if i!=j and term[s]['country_id']==term[t]['country_id'] and np.isfinite(dm[i,j])]
   if same:
    j=min(same,key=lambda j:(dm[i,j],j));edges.add(tuple(sorted((i,j))))
 edges=sorted(edges)
 out=[]
 for i,j in edges:
  s,t=sel[i],sel[j]
  path=unify([conns[s][1],routepath(pred[i],nodes[i],nodes[j]),conns[t][1][::-1]])
  r=summarize(path,mode);r.update(id=f'{mode.upper()}-{len(out)+1:04}',from_hub=term[s]['hub_id'],to_hub=term[t]['hub_id'],from_country=term[s]['country_id'],to_country=term[t]['country_id'],demand_proxy=term[s]['local_transit_demand_proxy']+term[t]['local_transit_demand_proxy'],freight_proxy=term[s]['food_logistics_proxy']+term[t]['food_logistics_proxy'])
  if mode=='sea':
   r['port_access_paths']=[simplify(port_land[s]),simplify(port_land[t])]
   r['country_entry_permission_required']=term[s]['country_id']!=term[t]['country_id']
   r['navigation_depth_port_verified']=False
  else:
   r['country_entry_permission_required']=r['border_transitions']>0
  out.append(r)
 return out
roads=routes(road,road_conn,sorted(road_conn),'road')
print('road',len(roads),flush=True)
road_ids={q[k] for q in roads for k in ('from_hub','to_hub')}
sea_sel=sorted(set(sea_sel)|{i for i in sea_conn if term[i]['hub_id'] not in road_ids})
seas=routes(sea,sea_conn,sea_sel,'sea')
roadsea_ids=road_ids|{q[k] for q in seas for k in ('from_hub','to_hub')}
air_sel=sorted(set(air_sel)|{i for i in airport if term[i]['hub_id'] not in roadsea_ids})
print('sea',len(seas),flush=True)
rails=[dict(id=f'RAIL-{i+1:04}',road_corridor_reference=q['id'],from_hub=q['from_hub'],to_hub=q['to_hub'],length_km=q['length_km'],max_coarse_edge_grade_pct=q['max_coarse_edge_grade_pct'],demand_proxy=q['demand_proxy'],freight_proxy=q['freight_proxy'],actual_rail_grade_curve_stations_verified=False) for i,q in enumerate([q for q in roads if q['max_coarse_edge_grade_pct']<=2.5 and q['demand_proxy']>=8000000 and q['length_km']>=30])]
ap=[airport[i][0] for i in air_sel]
dm=np.array([[segment_dist(a,b) for b in ap] for a in ap])
airs=[]
for i,j in select_links(dm,air_sel,k=2):
 s,t=air_sel[i],air_sel[j];airs.append(dict(id=f'AIR-{len(airs)+1:04}',from_hub=term[s]['hub_id'],to_hub=term[t]['hub_id'],from_airport_cell=int(ap[i][0]*W+ap[i][1]),to_airport_cell=int(ap[j][0]*W+ap[j][1]),great_circle_km=round(float(dm[i,j]),3),actual_air_service_or_runway_verified=False,airspace_permission_verified=False))
for i,row in enumerate(term):
 row['selected_sea_terminal']=i in sea_sel;row['selected_air_terminal']=i in air_sel
 # expose unconnected, no fictional road/port added.
 row['road_connector_turn_cells']=simplify(road_conn[i][1]) if i in road_conn else []
 row['airport_connector_turn_cells']=simplify(airport[i][1]) if i in airport else []
put('transport-terminals.json',term)
put('road-corridors.json',roads);put('sea-corridors.json',seas);put('rail-corridor-candidates.json',rails);put('air-link-candidates.json',airs)
# Candidate graph connectivity includes paper air links, not actual reachable routes.
adj=collections.defaultdict(set)
for q in roads+seas+airs:
 a,b=q['from_hub'],q['to_hub'];adj[a].add(b);adj[b].add(a)
unseen={r['hub_id'] for r in term};comps=[]
while unseen:
 root=min(unseen);seen={root};q=[root]
 for u in q:
  for v in adj[u]-seen:seen.add(v);q.append(v)
 unseen-=seen;comps.append(sorted(seen))
summary={'city_hubs':len(term),'country_count':len(set(t['country_id'] for t in term)),'road_connector_candidates':len(road_conn),'road_corridors':len(roads),'rail_candidates':len(rails),'port_connectors':len(sea_conn),'selected_ports':len(sea_sel),'sea_corridors':len(seas),'airport_relief_candidates':len(airport),'selected_airports':len(air_sel),'air_links':len(airs),'road_cross_border_corridors':sum(q['border_transitions']>0 for q in roads),'road_water_overlay_review':sum(q['water_overlay_cells']>0 for q in roads),'combined_candidate_component_sizes':sorted([len(c) for c in comps],reverse=True),'isolated_hubs':[c[0] for c in comps if len(c)==1],'actual_infrastructure_verified':0,'actual_services_verified':0,'grid_shape':[H,W],'coarse_step':STEP,'road_and_sea_full_cell_medium_checked':True,'world_radius_km':R,'scope':'Geographic corridor design only, not actual transportation infrastructure, physically viable gradients, capacities or permission'}
put('transport-review.json',summary)
print(json.dumps(summary,ensure_ascii=False),flush=True)
