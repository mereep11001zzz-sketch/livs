from pathlib import Path
import sys,json,gzip,collections,hashlib,math,itertools,copy,numpy as np,heapq
P=Path(__file__).resolve().parent.parent; OUT=P/'w129-route'
exec(compile((P/'w126-access/build.py').read_text().split('def construct(')[0],'geo','exec'))
P=OUT.parent
sys.path.insert(0,str(P/'w127-daily'))
from replay import old,station_access,staff_update,BASE
from profiles import profile_routes
from pairsafe import shortest,split_count
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
h='N21-U05';src=P/'w128-route/route-network.json';doc=json.load(open(src))
p=next(p for p in doc['pilots'] if p['hub_id']==h and p['terrain']=='Hstrict')
base=old.NS[h];s=sampler(base,'Hstrict')
c=old.build_city(h);old.edge_updates(c,h,station_access(src));old.facility_updates(c,h,json.load(open(P/'w125-daily/facilities-adapted.json'))['facilities'])
staff=next(v for v in json.load(open(P/'w127-staff/exact-only/staff-duty-plan.json'))['variants'] if v['scenario']=='exact_duration_matched_75pct');staff=next(v for v in staff['hubs'] if v['hub_id']==h);sc=BASE.copy();staff_update(c,h,staff,sc)
def graph(c):return profile_routes({n['id']:n for n in c['nodes']},c['edges'],'stepfree',sc)
g=graph(c); before=json.load(open(P/'w128-route/diagnosis.json')); rows=next(x['after'] for x in before['results'] if x['hub_id']==h)
assert sum(x['persons'] for x in rows)==37
ids={n['id']:n for n in base['nodes'] if not n['id'].startswith('ALT') and n['valid_land_territory_catchment']};co={};groups=[]
for n in ids:
 if n in co:continue
 k=len(groups);q=[n];ls=[];co[n]=k
 while q:
  u=q.pop()
  if u in ids:ls.append(u)
  for v,*_ in g[u]:
   if v not in co:co[v]=k;q.append(v)
 groups.append(ls)
print('groups',[(i,len(x)) for i,x in enumerate(groups)],'demand',[(a['dest'],co[a['origin']],co[a['dest']]) for a in rows],flush=True)
# Fixed station/track/egress and prior candidate strips, buildings. Paths may touch common area at a true endpoint only.
fixed=[]
for ed in p['added_edges']:
 if ed.get('geometry_class')=='station_connector_candidate':continue
 for a,b in zip(ed['points_xyz_m'],ed['points_xyz_m'][1:]):
  rr=strip(a,b,ed.get('footprint_halfwidth_m',1.2))
  if rr:fixed.append((ed['id'],rr))
 if ed['kind']=='inclined_lift':
  er=ed['parameters']['emergency_egress']
  for a,b in [(er['points_xyz_m'][0],er['points_xyz_m'][-1])]+er['platform_connectors_xyz_m']:
   rr=strip(a,b,1.2)
   if rr:fixed.append((ed['id']+'egress',rr))
for t in p['terminal_nodes']:
 fixed.append((t['node_id'],t['common_circulation_polygon_xy_m']))
 for d in t['docks']:
  for typ,pp in d['polygons_xy_m'].items():
   if typ!='common_circulation':fixed.append((d['dock_node_id']+typ,pp))
fixed.extend(('facility',pp) for pp in polys[h])
# Rather than using ALT, route over a bounded local raster. Every graph segment must
# fit a 2.4 m corridor, terrain +/-3m, grade <=5%. Use intermediate elevations
# nearest ground, then separate candidate with +/-1.5m at waypoints if needed.
step=20.; axis=np.arange(-580.,581.,step);xy=np.array(list(itertools.product(axis,axis))); zz,ok=s(xy)
n=len(xy); lookup={tuple(q):i for i,q in enumerate(xy)}; coords=list(np.column_stack([xy,zz])); ndix={}
for id,nd in ids.items():
 a=[nd['x_m'],nd['y_m'],nd['z_Hstrict_m']]
 if abs(a[0])>598 or abs(a[1])>598:continue
 ndix[id]=len(coords);coords.append(a)
coords=np.array(coords)
def corridor(a,b,endpts=[],fine=False):
 d=np.linalg.norm(b[:2]-a[:2]);
 if d<1e-6 or abs(b[2]-a[2])/d>.05+1e-9:return False
 pp=strip(a,b,1.2);v=(b[:2]-a[:2])/d
 for oid,poly in fixed:
  rr=strip(a[:2]+min(2.5,d/3)*v,b[:2]-min(2.5,d/3)*v,1.2) if oid in endpts else pp
  if hit(rr,poly):return False
 return path_screen([a,b],s,1.2,3.)[1] is None
# First build buffered obstacle screening coarse using bounding boxes, with exact SAT for all potential graph edges.
bb=np.array([[min(q[0] for q in p),min(q[1] for q in p),max(q[0] for q in p),max(q[1] for q in p)] for _,p in fixed])
def check(a,b,endpts=[]):
 d=np.linalg.norm(b[:2]-a[:2])
 if d<1e-6 or abs(b[2]-a[2])/d>.05+1e-9:return False
 lo=np.minimum(a[:2],b[:2])-1.2;hi=np.maximum(a[:2],b[:2])+1.2
 inds=np.where((bb[:,0]<=hi[0])&(bb[:,1]<=hi[1])&(bb[:,2]>=lo[0])&(bb[:,3]>=lo[1]))[0]
 v=(b[:2]-a[:2])/d;pp=strip(a,b,1.2)
 for i in inds:
  oid,pol=fixed[i];rr=strip(a[:2]+min(2.5,d/3)*v,b[:2]-min(2.5,d/3)*v,1.2) if oid in endpts else pp
  if hit(rr,pol):return False
 return path_screen([a,b],s,1.2,3.)[1] is None
ii=[];jj=[];ww=[];tested=0;passed=0
def add(a,b,ends=[]):
 global tested,passed
 tested+=1
 if not check(coords[a],coords[b],ends):return
 passed+=1;w=float(np.linalg.norm(coords[a]-coords[b]));ii.extend([a,b]);jj.extend([b,a]);ww.extend([w,w])
m=len(axis)
dirs=[(x,y) for x in range(0,4) for y in range(-3,4) if (x>0 or y>0) and math.gcd(x,abs(y))==1]
for dx,dy in dirs:
 for i in range(m-dx):
  for j in range(max(0,-dy),min(m,m-dy)):
   a=i*m+j;b=(i+dx)*m+j+dy
   if ok[a] and ok[b] and abs(zz[a]-zz[b])<=.05*step*math.hypot(dx,dy):add(a,b)
print('grid',tested,passed,flush=True)
for id,a in ndix.items():
 delta=np.linalg.norm(xy-coords[a,:2],axis=1)
 for b in np.where(ok&(delta>1)&(delta<=65))[0]:add(a,b,[id])
print('with nodes',tested,passed,flush=True)
# Connect already-reachable components with zero cost only FOR search; never add virtual edges to replay.
# Search actual new routes between component sets, graph only new candidate segments.
G=csr_matrix((ww,(ii,jj)),shape=(len(coords),len(coords)))
accepted=[]; report=[]
for x,y in sorted({tuple(sorted([co[q['origin']],co[q['dest']]])) for q in rows}):
 starts=[ndix[k] for k in groups[x] if k in ndix];ends=[ndix[k] for k in groups[y] if k in ndix]
 if not starts or not ends:continue
 dist,pred,sourceidx=dijkstra(G,indices=starts,min_only=True,return_predecessors=True)
 end=min(ends,key=lambda v:dist[v]); rec={'components':[x,y],'length_m':None,'path':None}
 if np.isfinite(dist[end]):
  path=[end]
  while pred[path[-1]]>=0:path.append(int(pred[path[-1]]))
  path.reverse();rev={v:k for k,v in ndix.items()}
  rec.update(length_m=float(dist[end]),path=[coords[z].tolist() for z in path],start=rev[path[0]],end=rev[path[-1]])
 report.append(rec);print('route',x,y,rec['length_m'],flush=True)
(OUT/'search.json').write_text(json.dumps({'tested':tested,'passed':passed,'groups':groups,'routes':report},indent=2)+'\n')
