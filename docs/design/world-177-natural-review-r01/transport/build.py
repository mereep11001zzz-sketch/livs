"""W108: actual coarse four-neighbor routes, candidate geometry only. python build.py SOURCE OUTPUT."""
import hashlib,json,sys,pathlib,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from collections import defaultdict
src=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir(exist_ok=True)
def load(f):return json.load(open(src/f))
m=np.load(src/'combined-land-topology.npz');L=m['landmask'];O=m['largest_ocean_4near'];T=np.load(src/'territorial-allocation-candidate.npz')['territorial_index_candidate'];assert not (L&O).any()
old=load('sea-corridors.json');bad={x['route_id'] for x in load('final-territorial-allocation-candidate-impact.json')['affected_routes'] if x['mode']=='sea'};assert len(bad)==22
terms={x['hub_id']:x for x in load('transport-terminals.json')};road=load('road-corridors.json');air=load('air-link-candidates.json');survive=[x for x in old if x['id'] not in bad];mar=sorted({e[k] for e in old for k in ('from_hub','to_hub')})
def group(edges,nodes):
 a=defaultdict(set)
 for e in edges:
  u,v=e['from_hub'],e['to_hub'];a[u].add(v);a[v].add(u)
 seen=set();comp=[]
 for v in nodes:
  if v in seen:continue
  seen.add(v);z=[v]
  for u in z:
   for w in sorted(a[u]):
    if w not in seen:seen.add(w);z.append(w)
  comp.append(sorted(z))
 return sorted(comp,key=lambda x:(-len(x),x))
oldgraph=group(road+air+survive,terms);assert [len(x) for x in oldgraph]==[354,1,1]
def km(x,y):
 x=np.asarray(x);y=np.asarray(y);r,c=np.divmod(x,3000);rr,cc=np.divmod(y,3000);lat=np.arcsin(1-2*(r+.5)/1500);lt=np.arcsin(1-2*(rr+.5)/1500);dlon=(cc-c)*np.pi/1500
 return 2500*np.arcsin(np.clip(np.sqrt(np.sin((lt-lat)/2)**2+np.cos(lat)*np.cos(lt)*np.sin(dlon/2)**2),0,1))
def dist(path):
 return round(float(np.sum(km(path[:-1],path[1:]))),3)
checks=0
def record(path,mask):
 global checks
 path=list(map(int,path));a=np.array(path);r,c=np.divmod(a,3000);assert mask.ravel()[a].all();assert np.all(abs(np.diff(r))+abs(np.diff(c))==1);checks+=2*len(a)-1
 v=T.ravel()[a];return {'cells':path,'cell_count':len(path),'distance_km':dist(path),'territorial_candidate_codes_in_order':[int(x) for i,x in enumerate(v) if i==0 or x!=v[i-1]]}
class Region:
 def __init__(self,edges):
  allcells=np.array([terms[e[k]]['cell'] for e in edges for k in ('from_hub','to_hub')]);r,c=np.divmod(allcells,3000)
  self.r0=max(0,r.min()-200);self.r1=min(1500,r.max()+201);self.c0=max(0,c.min()-240);self.c1=min(3000,c.max()+241)
  self.H=self.r1-self.r0;self.W=self.c1-self.c0;self.box=(slice(self.r0,self.r1),slice(self.c0,self.c1))
  self.ids=np.arange(self.H*self.W).reshape(self.H,self.W);self.glob=(np.arange(self.r0,self.r1)[:,None]*3000+np.arange(self.c0,self.c1)[None,:]).ravel()
  self.land=self.make(L);self.sea=self.make(O);self.n=len(self.glob)
  self.owner={}
 def loc(self,c):
  r,c=divmod(int(c),3000)
  return (r-self.r0)*self.W+c-self.c0 if self.r0<=r<self.r1 and self.c0<=c<self.c1 else None
 def make(self,mask):
  m=mask[self.box];i=self.ids
  v1=m[:,:-1]&m[:,1:];v2=m[:-1,:]&m[1:,:]
  u=np.r_[i[:,:-1][v1],i[:-1,:][v2]];v=np.r_[i[:,1:][v1],i[1:,:][v2]];w=km(self.glob[u],self.glob[v])
  return coo_matrix((np.r_[w,w],(np.r_[u,v],np.r_[v,u])),shape=(len(self.glob),len(self.glob))).tocsr()
 def path(self,pred,s,t):
  q=[int(t)]
  while q[-1]!=s:
   q.append(int(pred[q[-1]]));assert q[-1]>=0 and len(q)<=self.n
  return list(map(int,self.glob[q[::-1]]))
 def endpoint(self,h):
  t=terms[h];g=t['cell'];s=self.loc(g);owner=int(T.ravel()[g]);assert L.ravel()[g]
  ds,ps=dijkstra(self.land,indices=s,return_predecessors=True)
  if owner not in self.owner:self.owner[owner]=self.make(L&(T==owner))
  d0,p0=dijkstra(self.owner[owner],indices=s,return_predecessors=True)
  # Search candidate shores under explicit access cap; original port if valid included (even if not shortest).
  def shores(d,p,limit,scope):
   a=np.flatnonzero(d<=limit);gids=self.glob[a];rr,cc=np.divmod(gids,3000);items=[]
   for u,gid,rr,cc in zip(a,gids,rr,cc):
    for v in (gid-3000,gid+3000,gid-1 if cc>0 else -1,gid+1 if cc<2999 else -1):
     if v<0 or v>=4500000 or not O.ravel()[v] or self.loc(v) is None:continue
     items.append((float(d[u]+km(gid,v)),int(u),int(self.loc(v))))
   # Up to eight distinct coastal alternative points with at least 8km separation.
   ss=[]
   for cost,u,v in sorted(items):
    if any(km(self.glob[v],self.glob[z['ocean']])<8 for z in ss):continue
    ss.append({'shore':u,'ocean':v,'access_cost':cost,'path':self.path(p,s,u),'scope':scope})
    if len(ss)>=8:break
   return ss
  original=[]
  pa,po=t['port_land_cell'],t['port_ocean_cell']
  if L.ravel()[pa] and O.ravel()[po] and self.loc(pa) is not None and self.loc(po) is not None:
   a,b=self.loc(pa),self.loc(po)
   if np.isfinite(ds[a]):original=[{'shore':a,'ocean':b,'access_cost':float(ds[a]+km(pa,po)),'path':self.path(ps,s,a),'scope':'old_port_location'}]
  same=shores(d0,p0,100,'same_candidate_owner')
  mixed=shores(ds,ps,100,'owner_crossing_possible')
  candidates=[];seen=set()
  for v in original+same+mixed:
   key=(v['shore'],v['ocean'],tuple(v['path']))
   if key in seen:continue
   seen.add(key);candidates.append(v)
  return {'s':s,'ds':ds,'ps':ps,'d0':d0,'p0':p0,'original':original,'same':same,'mixed':mixed,'candidates':candidates}
 def solve_sea(self,ua,va):
  if not ua or not va:return None
  # Dijkstra per source coastal point; minimize land-including cost among shortlisted ports.
  inds=sorted(set(a['ocean'] for a in ua));values,pred=dijkstra(self.sea,indices=inds,return_predecessors=True)
  ip={s:i for i,s in enumerate(inds)};best=None
  for i,a in enumerate(ua):
   for j,b in enumerate(va):
    dd=values[ip[a['ocean']],b['ocean']]
    if not np.isfinite(dd) or dd<=0:continue
    score=float(dd+a['access_cost']+b['access_cost'])
    v=(score,i,j)
    if best is None or v<best:best=v
  if best is None:return None
  score,i,j=best;a,b=ua[i],va[j];p=self.path(pred[ip[a['ocean']]],a['ocean'],b['ocean'])
  g1,g2=int(self.glob[a['shore']]),int(self.glob[b['shore']]);o1,o2=p[0],p[-1]
  for q,r in [(g1,o1),(g2,o2)]:
   x,y=divmod(q,3000);xx,yy=divmod(r,3000);assert abs(x-xx)+abs(y-yy)==1
  return {'from_shore':g1,'to_shore':g2,'from_ocean':o1,'to_ocean':o2,'from_access':record(a['path'],L),'sea':record(p,O),'to_access':record(b['path'][::-1],L),'scope_from':a['scope'],'scope_to':b['scope'],'total_candidate_distance_km':round(score,3)}
results=[];epdata={}
for name,edges in [('central',[e for e in old if e['id'] in bad and terms[e['from_hub']]['coord'][0]<0]),('east-arabia',[e for e in old if e['id'] in bad and terms[e['from_hub']]['coord'][0]>=0])]:
 reg=Region(edges); ep={}
 for h in sorted(set(e[k] for e in edges for k in ('from_hub','to_hub'))):
  ep[h]=reg.endpoint(h)
  a=ep[h]
  epdata[h]={'old_hub_cell':terms[h]['cell'],'old_port_land':terms[h]['port_land_cell'],'old_port_ocean':terms[h]['port_ocean_cell'],'old_port_still_ocean':bool(O.ravel()[terms[h]['port_ocean_cell']]),'original_port_candidates':len(a['original']),'same_owner_100km_coastal_candidates':len(a['same']),'any_owner_100km_coastal_candidates':len(a['mixed']),'original_hub_unchanged':True}
 for e in edges:
  u,v=e['from_hub'],e['to_hub'];a,b=ep[u],ep[v]
  orig=reg.solve_sea(a['original'],b['original'])
  sam=reg.solve_sea(a['same'],b['same'])
  new=reg.solve_sea(a['candidates'],b['candidates'])
  direct=record(reg.path(a['ps'],a['s'],b['s']),L) if np.isfinite(a['ds'][b['s']]) else None
  results.append({'route_id':e['id'],'from_hub':u,'to_hub':v,'old_sea_distance_km':e['length_km'],'region':name,'crop':[int(reg.r0),int(reg.r1),int(reg.c0),int(reg.c1)],'old_port_reroute':orig,'same_owner_shore_replacement':sam,'best_shortlisted_shore_replacement':new,'direct_land_candidate':direct})
  print(e['id'], 'old',orig and orig['total_candidate_distance_km'],'same',sam and sam['total_candidate_distance_km'],'new',new and new['total_candidate_distance_km'],'land',direct and direct['distance_km'],flush=True)
 assert len(ep)>0
 del reg,ep
assert len(results)==22
# Connectivity on old nodes, as alternatives only. W107 3 actual graph candidate connectors carried separately.
sea_added=[r for r in results if r['best_shortlisted_shore_replacement']];direct_added=[r for r in results if r['direct_land_candidate']]
w107=load('routes.json');w107edges=[]
for r in w107['candidate_routes']:
 c=r['land_candidates']['any_border'];assert c
 w107edges.append({'from_hub':r['hub_id'],'to_hub':c['target']})
nodes397=[r['hub_id'] for r in load('hubs.json')];assert len(set(nodes397))==397 and set(terms)<=set(nodes397)
def sizes(edges,nodes):return list(map(len,group(edges,nodes)))
graph={'old_356_before':sizes(road+air+old,terms),'old_356_after_W106':sizes(road+air+survive,terms),'old_356_after_maritime_candidates':sizes(road+air+survive+sea_added,terms),'old_356_after_land_or_maritime':sizes(road+air+survive+sea_added+direct_added,terms),'old_356_after_plus_W107_priority':sizes(road+air+survive+sea_added+direct_added+[e for e in w107edges if e['from_hub'] in terms],terms),'old117_sea_after_W106':sizes(survive,mar),'old117_sea_after_sea_candidates':sizes(survive+sea_added,mar),'old_356_roads_sea_after_land_or_maritime':sizes(road+survive+sea_added+direct_added,terms),'397_scope_diagnostic_not_full_network':sizes(road+air+survive+sea_added+direct_added+w107edges,nodes397)}
json.dump({'fixed_commit':'cf3abd30e421bc55b65c8f9bdc6d8bc75b6976e3','input_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in src.iterdir() if p.is_file()},'candidate_routes':sorted(results,key=lambda x:x['route_id']),'endpoints':epdata,'graph':graph,'W107_priority_edges':w107edges,'checks':checks,'limitations':'Local crop, shortest among up to 8 coastal points per profile, access <=100km comparison, old port replacement may cross candidate labels, not legal rights or vessel viability or full 397 graph.'},open(out/'routes-all22.json','w'),indent=2)
print(graph)
