from pathlib import Path
import sys, importlib.util, json, gzip, collections, hashlib, math, copy, itertools, numpy as np
P=Path(__file__).resolve().parent.parent;OUT=P/'w128-route'
exec(compile((P/'w126-access/build.py').read_text().split('def construct(')[0],'w126geo','exec'))
P=OUT.parent
sys.path.insert(0,str(P/'w127-daily'))
from replay import old,station_access,staff_update,BASE
from profiles import profile_routes
from pairsafe import shortest,split_count
src=P/'w127-station/flow-expanded.json'
doc=json.load(open(src)); acc=station_access(src)
staff=next(v for v in json.load(open(P/'w127-staff/exact-only/staff-duty-plan.json'))['variants'] if v['scenario']=='exact_duration_matched_75pct')
staff={h['hub_id']:h for h in staff['hubs']}
prior=json.load(gzip.open(P/'w127-daily/combined-exact-only.json.gz')); prior={h['hub_id']:h for h in prior['results']}
sc=BASE.copy()
sc['stepfree_pct']=10
fac=json.load(open(P/'w125-daily/facilities-adapted.json'))['facilities']
def build(h):
 c=old.build_city(h); old.edge_updates(c,h,acc);old.facility_updates(c,h,fac)
 if h in staff:staff_update(c,h,staff[h],sc)
 return c
def graph(c):
 return {pf:profile_routes({n['id']:n for n in c['nodes']},c['edges'],pf,sc) for pf in ['ordinary','stepfree']}
def misses(c,g):
 ff={f['id']:f for f in c['facilities']};rows=[]
 for e in c['episodes']:
  for pf,n in zip(['ordinary','stepfree'],e.get('profile_counts',split_count(e['persons'],(90,10)))):
   if not n:continue
   d=ff[e['facility_id']]['node']
   if shortest(g[pf],e['origin_zone'],d)[0] is None:rows.append(dict(cohort_id=e['cohort_id'],profile=pf,persons=n,origin=e['origin_zone'],dest=d,facility=e['facility_id'],staff=e.get('staff',False)))
 return rows
def comp(g,ns):
 co={};i=0
 for node in ns:
  if node in co:continue
  q=[node];co[node]=i
  while q:
   for v,_,_ in g[q.pop()]:
    if v not in co:co[v]=i;q.append(v)
  i+=1
 return co
for p in doc['pilots']:
 h=p['hub_id']
 if p['terrain']!='Hstrict' or not prior[h]['totals']['out_no_path']:continue
 c=build(h);g=graph(c);rows=misses(c,g)
 print(h,sum(x['persons'] for x in rows),collections.Counter({pf:sum(x['persons'] for x in rows if x['profile']==pf) for pf in g}),flush=True)
 for a in rows: print(a,flush=True)
 assert sum(x['persons'] for x in rows)==prior[h]['totals']['out_no_path']
# search a finite catalogue of cardinal, diagonal, and longer local straight chords;
# never bridge a void; cut/fill <=3m and exact grade; stairs only ordinary.
results=[]; total=0
for p in doc['pilots']:
 h=p['hub_id']
 if p['terrain']!='Hstrict' or not prior[h]['totals']['out_no_path']:continue
 c=build(h);g=graph(c);rows=misses(c,g)
 base=next(x for x in old.NS.values() if x['hub_id']==h);s=sampler(base,'Hstrict')
 nd={n['id']:n for n in base['nodes'] if abs(n['x_m'])<=600.001 and abs(n['y_m'])<=600.001 and not n['id'].startswith('ALT')}
 fixed=[]
 for ed in p['added_edges']:
  if ed.get('geometry_class')=='station_connector_candidate':continue
  for a,b in zip(ed['points_xyz_m'],ed['points_xyz_m'][1:]):
   r=strip(a,b,ed.get('footprint_halfwidth_m',1.2))
   if r:fixed.append((ed['id'],r))
  if ed['kind']=='inclined_lift':
   er=ed['parameters']['emergency_egress']
   for a,b in [(er['points_xyz_m'][0],er['points_xyz_m'][-1])]+er['platform_connectors_xyz_m']:
    r=strip(a,b,1.2)
    if r:fixed.append((ed['id']+'egress',r))
 for sta in p['terminal_nodes']:
  fixed.append((sta['node_id'],sta['common_circulation_polygon_xy_m']))
  for dock in sta['docks']:
   for k,v in dock['polygons_xy_m'].items():
    if k!='common_circulation':fixed.append((dock['dock_node_id']+k,v))
 fixed += [('facility',pp) for pp in polys[h]]
 cs={pf:comp(g[pf],list(nd)) for pf in g};cand=[];reject=collections.Counter()
 for a,b in itertools.combinations(nd.values(),2):
  x=np.array([a['x_m'],a['y_m'],a['z_Hstrict_m']]);y=np.array([b['x_m'],b['y_m'],b['z_Hstrict_m']]);d=float(np.linalg.norm(y[:2]-x[:2]))
  if not 5<d<=325 or cs['stepfree'][a['id']]==cs['stepfree'][b['id']]:continue
  grade=abs(y[2]-x[2])/d
  typ='path';step=bool(grade<=.05)
  if not step and cs['ordinary'][a['id']]==cs['ordinary'][b['id']]:continue
  if grade>.12:
   st=stair(d,x[2],y[2])
   if st is None:reject['stairs_fit']+=1;continue
   pts,par=st;pts=transform(pts,x[:2],y[:2]);typ='stairs'
  else:pts=[x.tolist(),y.tolist()];par={}
  chk,rs=path_screen(pts,s,1.2,3.0)
  if rs:reject[rs]+=1;continue
  # screen entire corridor against geometry; endpoint common circulation touch allowed only if endpoint is station.
  footprint=strip(x,y,1.2)
  # trim 2.5m at each connecting node only where existing non-building walkway may intersect;
  # full corridor checked against buildings, docks, egress, queue, tracks.
  v=(y[:2]-x[:2])/d
  core=strip(x[:2]+2.5*v,y[:2]-2.5*v,1.2)
  collision=[]
  for oid,poly in fixed:
   test=core if oid in [a['id'],b['id']] else footprint
   if hit(test,poly):collision.append(oid)
  if collision:reject['footprint_conflict']+=1;continue
  e=dict(id=f"W128_{h}_{len(cand):04}",kind=typ,length_m=chk['length_m'],geometry_pass=True,stepfree_candidate=step,max_segment_grade_pct=grade*100 if typ=='path' else None,planned_speed_m_s=1 if typ=='path' else .55,provisional_persons_per_hour=360,points_xyz_m=pts,footprint_halfwidth_m=1.2,geometry_class='W128 local pedestrian corridor candidate',structure_verified=False,ground_verified=False,capacity_verified=False,ownership_verified=False,parameters=par,**{k:v for k,v in chk.items() if k!='length_m'},**{'from':a['id'],'to':b['id']})
  cand.append((e,footprint))
 # iterative select for missing people only, plus connector chain via components; rank by immediate gain and length
 selected=[]; cg=copy.deepcopy(c);remaining=rows
 while remaining:
  gg=graph(cg); cc={pf:comp(gg[pf],list(nd)) for pf in gg};choices=[]
  for ed,poly in cand:
   a,b=ed['from'],ed['to']
   if any(q['id']==ed['id'] for q in selected):continue
   if any(hit(poly,pp) for q,pp in [(q,strip(q['points_xyz_m'][0],q['points_xyz_m'][-1],1.2)) for q in selected]):continue
   gain=0
   for q in remaining:
    pf=q['profile']
    if pf=='stepfree' and not ed['stepfree_candidate']:continue
    ca,cb=cc[pf][a],cc[pf][b];co,cd=cc[pf][q['origin']],cc[pf][q['dest']]
    if ca!=cb and {ca,cb}=={co,cd}:gain+=q['persons']
   if gain:choices.append((-gain,ed['length_m'],ed))
  if not choices:
   # Candidate component graph: a multistage solution rather than an artificial edge.
   # Dijkstra at component level on eligible physical corridors; use first step of shortest feasible chain.
   cg2={pf:collections.defaultdict(list) for pf in gg}
   for ed,pl in cand:
    if any(q['id']==ed['id'] for q in selected):continue
    if any(hit(pl,strip(q['points_xyz_m'][0],q['points_xyz_m'][-1],1.2)) for q in selected):continue
    for pf in gg:
     if pf=='stepfree' and not ed['stepfree_candidate']:continue
     ca,cb=cc[pf][ed['from']],cc[pf][ed['to']]
     if ca!=cb:
      cg2[pf][ca].append((cb,ed['length_m'],ed['id']))
      cg2[pf][cb].append((ca,ed['length_m'],ed['id']))
   counts=collections.Counter();eds={ed['id']:ed for ed,_ in cand}
   for q in remaining:
    pf=q['profile'];start=cc[pf][q['origin']];goal=cc[pf][q['dest']]
    todo=[(0,start,())]; seen=set()
    while todo:
     dd,cur,path=heapq.heappop(todo)
     if cur in seen:continue
     seen.add(cur)
     if cur==goal:
      if path:counts[path[0]]+=q['persons']
      break
     for nb,cost,eid in cg2[pf][cur]:
      if nb not in seen:heapq.heappush(todo,(dd+cost,nb,path+(eid,)))
   if not counts:break
   choices=[(-k,eds[eid]['length_m'],eds[eid]) for eid,k in counts.items()]

  _,_,ed=min(choices,key=lambda q:(q[0],q[1],q[2]['id']));selected.append(ed)
  cg['edges'].append(dict(id=ed['id'],a=ed['from'],b=ed['to'],length_km=ed['length_m']/1000,grade=(ed['max_segment_grade_pct'] or 0)/100,modes=['walk'],access_class=ed['kind'],geometry_pass=True,stepfree_pass=ed['stepfree_candidate'],persons_h={'walk':360},kmh=ed['planned_speed_m_s']*3.6))
  remaining=misses(cg,graph(cg))
 if len(remaining)==len(rows):selected=[]
 p['added_edges']+=selected
 d={r['cohort_id']+':'+r['profile'] for r in remaining}
 for r in rows:r['recovered']=r['cohort_id']+':'+r['profile'] not in d
 print(h,'checked',len(cand),'selected',[(x['from'],x['to'],x['kind']) for x in selected],'remain',sum(r['persons'] for r in remaining),flush=True)
 results.append(dict(hub_id=h,before=rows,after=remaining,accepted=selected,passed_geometry_count=len(cand),rejections=dict(reject)))
 total+=sum(r['persons'] for r in remaining)
doc['w128']=dict(source_sha256=digest(src),scope='Only additional nonpowered pedestrian corridors; conditional synthetic site; no physical construction',before_no_path=108,after_no_path=total,results=results)
(OUT/'route-network.json').write_text(json.dumps(doc,indent=2)+'\n')
(OUT/'diagnosis.json').write_text(json.dumps(doc['w128'],indent=2)+'\n')
