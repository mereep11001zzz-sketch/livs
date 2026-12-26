from pathlib import Path
import numpy as np,csv,gzip,json,hashlib,subprocess,heapq,math
P=Path(__file__).resolve().parent; R=P.parent; B='13570f7789ed55360dfeb62757e8e902b6f1938a';G=R/'livs-geo-cache'
source=[]
def verify(local,path):
 p=R/local; raw=p.read_bytes(); blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 expect=subprocess.check_output(['git','-C',str(G),'rev-parse',B+':docs/design/'+path],text=True).strip();assert blob==expect,(local,blob,expect)
 source.append(dict(local=local,path='docs/design/'+path,git_blob=blob,sha256=hashlib.sha256(raw).hexdigest()))
 return p
def read(p): return list(csv.DictReader(open(p,encoding='utf-8-sig')))
a=np.load(verify('w121-recovered/ecology-source/territorial-allocation-candidate.npz','world-177-natural-review-r01/ledger/territorial-allocation-candidate.npz'))['territorial_index_candidate'];H,W=a.shape
rows=list(csv.DictReader(gzip.open(verify('w131-country/new-five-cell-allocation.csv.gz','world-district-country-conditions-r01/w131-country/new-five-cell-allocation.csv.gz'),'rt')))
pol=list(csv.DictReader(gzip.open(verify('w132-country/new-five-cell-policy.csv.gz','world-reference-production-evidence-r01/w132-country/new-five-cell-policy.csv.gz'),'rt')))
prev=read(verify('w132-country/new-five-policy-comparison.csv','world-reference-production-evidence-r01/w132-country/new-five-policy-comparison.csv'))
ct=read(verify('w132-country/country-177-water-demand-and-conditions.csv','world-reference-production-evidence-r01/w132-country/country-177-water-demand-and-conditions.csv'))
hub=read(verify('w130-urban/hub-crosswalk.csv','world-production-inputs-r01/w130-urban/hub-crosswalk.csv'))
ids={int(c['stable_grid_index']):c['country_id'] for c in ct};names={c['country_id']:c['livs_name'] for c in ct}
T=R/'w121-recovered/terrain-base';z=np.fromfile(T/'Hstrict-z.bin','i2').reshape(H,W);land=np.fromfile(T/'Hstrict-land.bin','u1').reshape(H,W).astype(bool)
for f,expected in [('Hstrict-z.bin','64e08bc5b05b51e262c385ea3af12655a89b7a9f75535d4640cfc85a810bbf0b'),('Hstrict-land.bin','f20a768d0e5eef894f078fe83c87062798f8afa6e2dfda9ff6ac1ce5ca0bad7e')]:
 digest=hashlib.sha256((T/f).read_bytes()).hexdigest();assert digest==expected
 source.append(dict(local=str((T/f).relative_to(R)),sha256=digest,provenance='W121 recovered Hstrict raw array'))
assert len(ids)==177 and len(rows)==4043 and (a>179).sum()==697
assert sum(int(c['migration_candidate_total']) for c in ct)==500000000
assert all(int(a[int(r['row']),int(r['col'])])==int(r['stable_grid_index']) for r in rows)
assert all(not c['actual_population'] and not c['actual_road_capacity'] for c in ct)
lat=np.arcsin(1-2*(np.arange(H)+.5)/H); dx=2*1250*np.arcsin(np.cos(lat)*np.sin(np.pi/W)); dy=1250*np.abs(np.diff(lat));A=4*np.pi*1250000**2/(H*W)
# W105 hub cell is kept only when still own country's W108 raster and Hstrict land.
hub_valid={}
for h in hub:
 y,x=divmod(int(h['W105_cell_id']),W)
 if land[y,x] and ids.get(int(a[y,x]))==h['country_id']:hub_valid[(y,x)]=h
def run(starts,bounds,threshold,own=None):
 y0,y1,x0,x1=bounds;dist={p:0. for p in starts};parents={};q=[(0.,p) for p in starts];heapq.heapify(q)
 while q:
  d,p=heapq.heappop(q)
  if d!=dist[p]:continue
  y,x=p
  for dy0,dx0 in [(1,0),(-1,0),(0,1),(0,-1)]:
   yy,xx=y+dy0,x+dx0
   if not(y0<=yy<y1 and x0<=xx<x1) or not land[yy,xx] or int(a[yy,xx]) not in ids or (own and a[yy,xx]!=own):continue
   km=float(dx[y] if dx0 else dy[min(y,yy)]);grade=abs(int(z[y,x])-int(z[yy,xx]))/(km*10)
   if grade>threshold:continue
   nd=d+km;pp=(yy,xx)
   if nd<dist.get(pp,float('inf')):dist[pp]=nd;parents[pp]=p;heapq.heappush(q,(nd,pp))
 return dist,parents
def pathway(end,parent):
 out=[end]
 while out[-1] in parent:out.append(parent[out[-1]])
 return out[::-1]
def stats(path):
 grades=[];border=0
 for (y,x),(yy,xx) in zip(path,path[1:]):
  km=dx[y] if x!=xx else dy[min(y,yy)];grades.append(abs(int(z[y,x])-int(z[yy,xx]))/(float(km)*10));border+=int(a[y,x]!=a[yy,xx])
 return max(grades,default=0),border,';'.join(dict.fromkeys(ids[int(a[y,x])] for y,x in path))
results=[];paths=[];internals=[]
for code in range(175,180):
 cid=ids[code]; rs=[r for r in rows if int(r['stable_grid_index'])==code]; elig=[(int(r['row']),int(r['col'])) for r in rs if int(r['eligible6'])]
 yy,xx=zip(*[(int(r['row']),int(r['col'])) for r in rs]); bounds=(max(min(yy)-80,0),min(max(yy)+81,H),max(min(xx)-80,0),min(max(xx)+81,W))
 mapping={int(r['cell_id']):int(r['component']) for r in pol if r['country_id']==cid and r['scenario']=='BASE'}
 comps={k:[p for p in elig if mapping[p[0]*W+p[1]]==k] for k in sorted(set(mapping.values())-{0})}
 largest=max(comps,key=lambda k:len(comps[k]))
 for thr in [6,12]:
  d0,pp0=run(comps[largest],bounds,thr,own=code)
  for k,cells in comps.items():
   found=[p for p in cells if p in d0]; ends=min(found,key=lambda p:d0[p]) if found else None
   path=pathway(ends,pp0) if ends is not None else []
   if path:assert all(a[y,x]==code for y,x in path)
   internals.append(dict(country_id=cid,threshold_pct=thr,component=k,largest_component=largest,component_size=len(cells),reached_cells=len(found),minimum_candidate_path_km=round(d0[ends],3) if ends is not None else '',actual_capacity=''))
  # Each component independently: route may traverse adjacent owned nations; no political permission inferred.
  for k,cells in comps.items():
   ds,pp=run(cells,bounds,thr)
   candidates=[p for p in hub_valid if p in ds and hub_valid[p]['country_id']!=cid]
   end=min(candidates,key=lambda p:ds[p]) if candidates else None
   path=pathway(end,pp) if end is not None else []
   gr,borders,sequence=stats(path); assert gr<=thr+1e-8
   h=hub_valid[end] if end is not None else {}
   r=dict(country_id=cid,threshold_pct=thr,component=k,component_size=len(cells),search_reached_cells=len(ds),hub_candidates_reached=len(candidates),nearest_hub=h.get('hub_id',''),nearest_hub_country=h.get('country_id',''),distance_km=round(ds[end],3) if end is not None else '',edge_count=len(path)-1 if path else '',max_edge_grade_pct=round(gr,5) if path else '',country_crossings=borders if path else '',countries=sequence,status='geometry_corridor_only' if path else 'not_reached_in_bounded_screen',actual_capacity='',boundary_permission='',route_id=f'{cid}-{thr}-{k}')
   results.append(r)
   for i,(y,x) in enumerate(path):paths.append(dict(route_id=r['route_id'],order=i,row=y,col=x,cell_id=y*W+x,country_id=ids[int(a[y,x])],height_m=int(z[y,x])))
   assert all(land[y,x] and int(a[y,x]) in ids for y,x in path)
def out(f,r):
 with open(P/f,'w',newline='',encoding='utf8') as fd:w=csv.DictWriter(fd,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
out('corridor-screen.csv',results);out('corridor-paths.csv',paths);out('domestic-components.csv',internals)
# Integer allocation preserving budgets: compare policy 10/50/10/30 vs 15/45/10/30 vs smallest whole 1% housing fraction that fits each domain.
def alloc(u,r,n,h,um,rm):
 cap=int(A*h); au=min(u,n*(cap//um))
 # allocate urban across cells first, deterministic packed; then remaining per-cell rural floor.
 q,rem=divmod(au,cap//um) if cap//um else (0,0)
 ruralcap=q*((cap-(cap//um)*um)//rm)+(1 if rem else 0)*((cap-rem*um)//rm)+(n-q-(1 if rem else 0))*(cap//rm)
 return au,min(r,ruralcap)
housing=[]
for c in ct:
 cid=c['country_id']
 if cid not in ['P143','P144','P145','P146','P147']:continue
 rr=[r for r in rows if r['country_id']==cid and r['eligible6']=='1']; n=len(rr)
 co=[r for r in pol if r['country_id']==cid and r['scenario']=='BASE']; sizes={k:sum(int(r['component'])==k for r in co) for k in set(int(r['component']) for r in co)-{0}}
 u,r=int(c['migration_candidate_urban']),int(c['migration_candidate_rural'])
 for domain,nn in [('all',n),('largest',max(sizes.values()))]:
  for mode,um,rm in [('standard',120,250),('compact',60,180)]:
   for frac in [.10,.15,.20,.22,.26,.30,.60]:
    au,ar=alloc(u,r,nn,frac,um,rm);assert au<=u and ar<=r
    food=max(0,.60-frac)
    housing.append(dict(country_id=cid,domain=domain,eligible_cells=nn,mode=mode,housing_fraction=frac,food_fraction=round(food,4),industry_fraction=.10,protected_fraction=.30,urban_placed=au,rural_placed=ar,unplaced=u+r-au-ar,nominal_housing_lower_bound_pct=100*(u*um+r*rm)/(nn*A),actual_capacity=''))
out('housing-land-sensitivity.csv',housing)
# Required import equivalents converted into explicitly artificial deliveries, not tonnage/yield.
imports=[]
for c in prev:
 if c['scenario']!='TRADE':continue
 meals=int(float(c['external_meals_per_day_proxy']))
 for cap in [1000,5000,10000]:
  imports.append(dict(country_id=c['country_id'],meal_equivalent_daily=meals,nominal_equivalents_per_delivery=cap,required_delivery_count=math.ceil(meals/cap),hypothetical_import_limit_people=c['external_food_proxy_assumed_max'],actual_inbound_capacity='',status='arithmetic_only_not_transport_or_nutrition'))
out('imports-throughput.csv',imports)
(P/'source-manifest.json').write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n')
summary=dict(base=B,scope='candidate_screen_not_real_network',cell_count=4043,detached_excluded=697,world_population=500000000,valid_hubs=len(hub_valid),corridors=len(results),with_path=sum(bool(r['nearest_hub']) for r in results),path_cells=len(paths),domestic_rows=len(internals),housing_rows=len(housing),imports_rows=len(imports),actual_capacity=None)
(P/'results.json').write_text(json.dumps(summary,indent=2)+'\n')
print(summary)
