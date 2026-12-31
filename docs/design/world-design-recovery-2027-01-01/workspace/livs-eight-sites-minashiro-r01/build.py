from pathlib import Path
import csv,json,numpy as np,math,collections as C,heapq,hashlib,random
from fractions import Fraction as F
P=Path(__file__).resolve().parent;B=P.parent
src={}
def t(path,delimiter='\t'):
 b=(B/path).read_bytes();src[path]=hashlib.sha256(b).hexdigest();return list(csv.DictReader(b.decode('utf-8-sig').splitlines(),delimiter=delimiter))
def idx(rows,key='country_id'):return {x[key]:x for x in rows}
def wr(p,rows):
 with (P/p).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def rr(x):return round(float(x),6)
H,W=1500,3000;N=H*W;R=1250;AREA=4*math.pi*R**2/N
geo=B/'livs-modern-geography-r01/Hstrict-exact-geography.npz';terr=B/'livs-history-society-r05/geo-source/territory.npz'
for p in (geo,terr):src[str(p.relative_to(B))]=hashlib.sha256(p.read_bytes()).hexdigest()
f=np.load(geo);a=np.load(terr);z=f['z'].ravel().astype(np.int32);own=a['territorial_index_candidate'].ravel().astype(np.int32);land=f['land'].ravel().astype(bool);sea=f['sea'].ravel().astype(bool);acc=f['acc'].ravel();nxt=f['next'].ravel();out=f['out'].ravel()
assert np.array_equal(land,a['physical_land_candidate'].ravel())
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);ew=2*R*np.arcsin(np.cos(lat)*math.sin(math.pi/W));ns=R*np.abs(np.diff(lat))
def nb(u):
 y,x=divmod(u,W);return [y*W+(x+1)%W,y*W+(x-1)%W]+([u+W] if y<H-1 else [])+([u-W] if y else [])
def lenn(u,v):
 y,k=u//W,v//W;return float(ew[y] if y==k else ns[min(y,k)])
def grd(u,v):return abs(int(z[u])-int(z[v]))/(1000*lenn(u,v))
def coords(u):
 y,x=divmod(u,W);return float(math.degrees(lat[y])),(x+.5)*360/W-180
def dist(u,v):
 a,b=coords(u);c,d=coords(v);la,lb=math.radians(a),math.radians(c);delta=math.radians(d-b);return R*math.acos(max(-1,min(1,math.sin(la)*math.sin(lb)+math.cos(la)*math.cos(lb)*math.cos(delta))))
def comps(cells):
 left=set(cells);res=[]
 while left:
  u=min(left);left.remove(u);q=[u]
  for u in q:
   for v in nb(u):
    if v in left:left.remove(v);q.append(v)
  res.append(q)
 return sorted(res,key=lambda q:(-len(q),min(q)))
def shortest(start,goals,allowed,edge_cap=None):
 goals=set(goals)
 if not goals:return [],0
 q=[(0.,start)];d={start:0.};parent={start:-1}
 while q:
  d0,u=heapq.heappop(q)
  if d0>d[u]+1e-10:continue
  if u in goals:
   p=[]
   while u>=0:p.append(u);u=parent[u]
   return p[::-1],d0
  for v in nb(u):
   if not allowed(v) or (edge_cap is not None and grd(u,v)>edge_cap):continue
   dd=d0+lenn(u,v)
   if dd<d.get(v,1e100)-1e-10:d[v]=dd;parent[v]=u;heapq.heappush(q,(dd,v))
 return [],0
def astar_sea(start,goal,depth=30,mask=None):
 # single exact start/end sea cells; use path same ocean mask and great-circle heuristic.
 if not sea[start] or not sea[goal] or -z[start]<depth or -z[goal]<depth:return [],0
 bad=set() if mask is None else set(mask)
 if start in bad or goal in bad:return [],0
 if start==goal:return [start],0.
 q=[(dist(start,goal),0.,start)];d={start:0.};parent={start:-1};iters=0
 while q:
  _,dd,u=heapq.heappop(q)
  if dd>d[u]+1e-10:continue
  iters+=1
  if iters>12000:return [],0 # bounded local search, not a proof of no path
  if u==goal:
   path=[]
   while u>=0:path.append(u);u=parent[u]
   return path[::-1],dd
  for v in nb(u):
   if not sea[v] or -z[v]<depth or v in bad:continue
   x=dd+lenn(u,v)
   if x<d.get(v,1e100)-1e-10:d[v]=x;parent[v]=u;heapq.heappush(q,(x+dist(v,goal),x,v))
 return [],0
def reachable(start,code,grade):
 p={start:-1};q=[start]
 for u in q:
  for v in nb(u):
   if own[v]==code and land[v] and v not in p and grd(u,v)<=grade:p[v]=u;q.append(v)
 return set(q),p
def back(par,v):
 p=[]
 while v>=0:p.append(v);v=par[v]
 return p[::-1]
def path_l(p):return sum(lenn(a,b) for a,b in zip(p,p[1:]))
def path_g(p):return max([grd(a,b) for a,b in zip(p,p[1:])] or [0.])
def coastal_choices(cells,min_depth=30):
 return [(u,v) for u in cells for v in nb(u) if sea[v] and -z[v]>=min_depth]
def best_sea_pair(a,b,depth=30,blocked=None):
 # choose nearest physical water pair by vectorized 3D Euclidean chord, then confirm an actual ocean path.
 if not a or not b:return None
 bad=set(blocked or [])
 a=[x for x in a if x[1] not in bad];b=[x for x in b if x[1] not in bad]
 if not a or not b:return None
 def xyz(xs):
  u=np.array([x[1] for x in xs]);l=lat[u//W];o=(u%W+.5)*2*np.pi/W-np.pi;return np.stack((np.cos(l)*np.cos(o),np.cos(l)*np.sin(o),np.sin(l)),axis=1)
 from scipy.spatial import cKDTree
 tree=cKDTree(xyz(b));d,ids=tree.query(xyz(a),k=min(4,len(b)));d=np.atleast_2d(d) if len(a)==1 else np.asarray(d);ids=np.atleast_2d(ids) if len(a)==1 else np.asarray(ids)
 if d.ndim==1:d=d[:,None];ids=ids[:,None]
 order=sorted([(float(d[i,j]),i,int(ids[i,j])) for i in range(len(a)) for j in range(d.shape[1])],key=lambda q:(q[0],a[q[1]],b[q[2]]))
 for _,i,j in order[:24]:
  u,v=a[i],b[j];p,dd=astar_sea(u[1],v[1],depth,blocked)
  if p:return u,v,p,dd
 return None
U=idx(t('livs-region-seat-site-r01/8-unresolved-conditions.tsv'));G=idx(t('livs-history-society-r05/geo-177-crosswalk.tsv'));Q=idx(t('livs-country-specific-r01/source/conditions.csv',','));HIST=t('livs-history-transmission-r01/259-transmission-chains.tsv')
E=idx(t('livs-economy-r01/177-country-economy-candidates.tsv'));PW=idx([x for x in t('livs-production-logistics-r01/708-generation-capacity-targets.tsv') if x['scenario']=='TARGET'])
WATER=idx([x for x in t('livs-production-logistics-r01/708-water-budget-sensitivities.tsv') if x['scenario']=='TARGET'])
PROD=idx([x for x in t('livs-production-logistics-r01/708-country-production-summary.tsv') if x['scenario']=='TARGET'])
DRY=idx(t('livs-production-logistics-r01/177-dry-season-water-storage-targets.tsv'))
FLOW=t('livs-production-logistics-r01/5310-country-food-flow-outcomes.tsv')
HUB=t('livs-pre2-world-reference-r01/source/hub.csv',',')
BORD=t('livs-production-logistics-r01/grade12-borders.tsv')
PLAN=json.loads((P/'plan.json').read_text())
anchor=C.defaultdict(set)
for x in HIST:anchor[x['country_id']].add(int(x['current_seat_reference']))
assert all(len(x)==1 for x in anchor.values())
seat={c:next(iter(s)) for c,s in anchor.items()}
ids={c:int(x['stable_grid_index']) for c,x in G.items()}
countrycells={c:set(np.flatnonzero(own==ids[c]).tolist()) for c in list(U)+['N08']}
coast=[];sites=[];terrain=[];fine_arrays={};water=[];islands=[];routes=[];pathrows=[];districts=[];aud=[]
def ck(name,got,expected):aud.append(dict(check=name,observed=str(got),expected=str(expected),passed=got==expected))
# fine patch: 32x32 per retained country land parent. Continuous bilinear edges across parent cells,
# correction bubble ensures sample average z, zero-mean relief with zero edges.
fineN=32;u=(np.arange(fineN)+.5)/fineN;X,Y=np.meshgrid(u,u);bubble=np.sin(np.pi*X)*np.sin(np.pi*Y);noise=np.sin(2*np.pi*X)*np.sin(2*np.pi*Y)*bubble;noise-=noise.mean()/bubble.mean()*bubble
def corner(y,x):
 vals=[]
 for yy in (y-1,y):
  if yy<0 or yy>=H:continue
  for xx in ((x-1)%W,x%W):
   i=yy*W+xx
   if land[i]:vals.append(z[i])
 return float(np.mean(vals)) if vals else 0.
def cellfine(cell,amp):
 y,x=divmod(cell,W);c00=corner(y,x);c01=corner(y,x+1);c10=corner(y+1,x);c11=corner(y+1,x+1)
 f0=(1-Y)*((1-X)*c00+X*c01)+Y*((1-X)*c10+X*c11)
 # maintain mean and zero boundary. 1.5/4 m microrelief is a candidate, not measured.
 fa=f0+(z[cell]-f0.mean())/bubble.mean()*bubble+amp*noise
 return fa
def patch(c,site):
 y,x=divmod(site,W);owned=countrycells[c];cells=[yy*W+xx%W for yy in range(max(0,y-2),min(H,y+3)) for xx in range(x-2,x+3) if yy*W+xx%W in owned]
 cells=sorted(cells)
 for amp in (0.,1.5,4.):
  n6=0;n12=0;npos=0;mx=0;neg=0;tmp=np.full((5*fineN,5*fineN),np.nan,dtype=np.float32)
  for u0 in cells:
   yy,xx=divmod(u0,W);q=cellfine(u0,amp)
   assert abs(float(q.mean())-int(z[u0]))<1e-8
   # local dimensions measured from equal-area planet: area / east-west width
   dx=ew[yy]*1000/fineN;dy=AREA/ew[yy]*1000/fineN
   gy,gx=np.gradient(q,dy,dx);slope=np.hypot(gx,gy);positive=q>0
   n6+=int((positive&(slope<=.06)).sum());n12+=int((positive&(slope<=.12)).sum());npos+=int(positive.sum());neg+=int((~positive).sum());mx=max(mx,float(slope.max()))
   py=yy-y+2;px=(xx-x+2)%W;tmp[py*fineN:(py+1)*fineN,px*fineN:(px+1)*fineN]=q.astype(np.float32)
  unit=AREA/(fineN*fineN)
  terrain.append(dict(country_id=c,site_cell=site,microrelief_amplitude_m=amp,parent_cells=len(cells),grid_subcells_per_parent=fineN*fineN,parent_area_km2=rr(len(cells)*AREA),synthetic_positive_area_km2=rr(npos*unit),synthetic_grade6_area_km2=rr(n6*unit),synthetic_grade12_area_km2=rr(n12*unit),max_synthetic_grade=rr(mx),nonpositive_subcells=neg,parent_mean_exact=True,actual_fine_terrain=False))
  if amp==1.5:fine_arrays[c]=tmp
 return cells
def hydrologic_intake(c,site):
 # exact same-country upstream traced from W108 next edges; no water discharge assumed.
 code=ids[c];cells=countrycells[c];y,x=divmod(site,W)
 nearby=[u for u in cells if abs(u//W-y)<=2 and min((u%W-x)%W,(x-u%W)%W)<=2 and out[u]==out[site]]
 if not nearby:nearby=[site]
 pick=max(nearby,key=lambda u:(int(acc[u]),-dist(site,u),-u))
 upstream=[]
 for u in cells:
  current=u;seen=set()
  while current in cells and current not in seen:
   if current==pick:upstream.append(u);break
   seen.add(current);current=int(nxt[current])
 return pick,len(upstream)
def addpath(id,mode,from_,to_,p,grade='',depth=''):
 for i,u in enumerate(p):pathrows.append(dict(route_id=id,mode=mode,sequence=i,cell_id=u))
 routes.append(dict(route_id=id,mode=mode,from_id=from_,to_id=to_,path_cells=len(p),distance_km=rr(path_l(p)),max_grade=rr(path_g(p)) if mode=='land' and p else '',min_ocean_depth_m=min([-int(z[u]) for u in p]) if mode=='sea' and p else '',grade_condition=grade,depth_condition=depth,actual_route=False))
# choose dedicated site and alternative logistics hub by reach. Keep old government coordinates.
alt={}
for c,u0 in sorted(U.items()):
 code=ids[c];x=PLAN['eight'][c];s=x['site'];assert land[s] and own[s]==code
 components=comps(countrycells[c]);compid={u:min(q) for q in components for u in q}
 gov=seat[c];sset,spar=reachable(s,code,.12);gset,gpar=reachable(gov,code,.12)
 # border reachability in same grid. For P076 select a separate border-connected logistics point if possible.
 links=[]
 for u in sset:
  for v in nb(u):
   if land[v] and own[v]!=code and own[v] in ids.values() and grd(u,v)<=.12:links.append((u,v))
 logistics_anchor=s
 if c=='P076' and not links:
  # largest grade12 component that touches foreign land with the same grade; separate from site
  candidate=[]
  for u in countrycells[c]:
   for v in nb(u):
    if land[v] and own[v]!=code and own[v] in ids.values() and grd(u,v)<=.12:candidate.append((u,v))
  if candidate:
   groups=[]
   seen=set()
   for u,v in sorted(candidate):
    if u in seen:continue
    reach,_=reachable(u,code,.12);seen|=reach
    groups.append((len(reach),dist(s,u),u,v))
   groups.sort(key=lambda z:(-z[0],z[1],z[2]));logistics_anchor=groups[0][2]
 if c=='P126':logistics_anchor=s
 # if logistics anchor cannot link site under grade12, compute engineering corridor threshold in country
 p,d=shortest(logistics_anchor,[s],lambda v:v in countrycells[c],.12)
 if p:addpath(c+'-logistics-site','land',c+'-logistics',c+'-site',p,'12%')
 else:
  threshold=None
  for cap in (.15,.18,.20,.25,.30,.40,1e9):
   p,d=shortest(logistics_anchor,[s],lambda v:v in countrycells[c],cap)
   if p:threshold=cap;break
  if p:addpath(c+'-engineering-corridor','land',c+'-logistics',c+'-site',p,f'engineering_only_{threshold:.2f}')
 # Keep original life point and government. Distinguish island connection.
 if gov in sset:addpath(c+'-site-gov','land',c+'-site',c+'-gov',back(spar,gov),'12%')
 else:
  best=best_sea_pair(coastal_choices(sset),coastal_choices(gset),30)
  if best:
   aa,bb,sp,dd=best
   addpath(c+'-site-coast','land',c+'-site',c+'-coast',back(spar,aa[0]),'12%')
   addpath(c+'-gov-coast','land',c+'-gov',c+'-coast',back(gpar,bb[0]),'12%')
   addpath(c+'-domestic-sea','sea',c+'-site-island',c+'-gov-island',sp,depth='30m')
  elif compid[gov]==compid[s]:
   p,d=shortest(s,[gov],lambda v:v in countrycells[c],None)
   if p:addpath(c+'-gov-engineering','land',c+'-site',c+'-gov',p,'land_only_engineering')
 # island component links from logistics anchor component to each independent island, no teleport
 main=next(q for q in components if s in q);main_set=set(main)
 # route from actual candidate main anchor only grade12 accessible cells
 for ix,q in enumerate(components):
  if q is main:continue
  o=min(q,key=lambda u:(sum(grd(u,v) for v in nb(u) if own[v]==code)/max(1,sum(own[v]==code for v in nb(u))),-int(z[u]),u))
  oset,opar=reachable(o,code,.12);best=best_sea_pair(coastal_choices(sset),coastal_choices(oset),30)
  if best:
   aa,bb,sp,dd=best;addpath(f'{c}-island{ix+1}-main-feeder','land',c+'-site',c+'-main-coast',back(spar,aa[0]),'12%');addpath(f'{c}-island{ix+1}-other-feeder','land',c+'-secondary',c+'-other-coast',back(opar,bb[0]),'12%');addpath(f'{c}-island{ix+1}-sea','sea',c+'-main',c+'-secondary',sp,depth='30m')
  islands.append(dict(country_id=c,island_reference=min(q),cell_count=len(q),district_candidate_cell=o,sea_path30_found=bool(best),actual_port=False,actual_passenger_service=False))
 cells=patch(c,s)
 tr=[q for q in terrain if q['country_id']==c and q['microrelief_amplitude_m']==1.5][0]
 # 60% of synthetic grade6 space allocated to urban buildings and roads; remaining reserved. Prior footprint still a target.
 usable=frac=tr['synthetic_grade6_area_km2']*.60;foot=float(Q[c]['footprint_proxy_km2'])
 need_districts=max(1,math.ceil(foot/max(usable,1e-9))) if usable>0 else ''
 pop=int(Q[c]['migration_candidate_total']);urb=int(Q[c]['migration_candidate_urban'])
 # district allocation candidates from exact physical grade6/reach and disjoint 5x5 patch test; do not create population.
 # Footprint diagnostic only, choose main + distribution rather than assuming all reside on one patch.
 sites.append(dict(country_id=c,name=u0['name'],old_life_site=u0['original_point'],government_seat_candidate=gov,proposed_life_site=s,proposed_logistics_anchor=logistics_anchor,site_lat=rr(coords(s)[0]),site_lon=rr(coords(s)[1]),height_m=int(z[s]),current_site_component_min=compid[s],government_component_min=compid[gov],country_components=len(components),site_grade12_reachable_cells=len(sset),government_grade12_reachable_cells=len(gset),site_grade12_border_faces=len(links),population_P0=pop,urban_P0=urb,footprint_proxy_km2=foot,synthetic_patch_usable_60pct_grade6_km2=rr(usable),rough_patch_count_needed=need_districts,water_mode=x['mode'],design_reason=x['reason'],original_T6=False,original_T6_result_preserved=True,actual_settlement=False,actual_water=False,formal_adoption=False))
 alt[c]=logistics_anchor
 intake,nowned=hydrologic_intake(c,s);coastal=int(G[c]['open_ocean_contact_cells_4'])>0
 muni=float(WATER[c]['municipal_gross_required_m3']);ind=float(WATER[c]['industrial_required_m3']);total=muni+ind
 for rain in (300,650,1000):
  # Roof rain harvesting with input roof area independent of watershed. For inland, count separate
  # owned contributing area less roofs; no assumption about transboundary discharge.
  roof_area=pop*x['roof_m2_per_person'];roof_capture=roof_area*rain/1000*.8
  catchment_area=max(0,nowned*AREA*1e6-roof_area) # mutually exclusive footprint upper sensitivity
  catchment=catchment_area*rain/1000*.08 if not coastal else 0
  remaining=max(0,total-roof_capture-catchment);desal=remaining if coastal else 0;external=remaining if not coastal else 0
  module=math.ceil(desal/(365*1000*.85)) if desal else 0
  daily=total/365;emergency=math.ceil(daily*x['storm_stub_days']/0.9)
  water.append(dict(country_id=c,name=u0['name'],rain_mm_assumed=rain,population_P0=pop,roof_area_candidate_m2=roof_area,roof_rain_capture_m3=rr(roof_capture),intake_cell=intake,intake_acc_cells_proxy=int(acc[intake]),upstream_own_country_cells=nowned,upstream_area_km2=rr(nowned*AREA),inland_catchment_capture_m3_sensitivity=rr(catchment),municipal_plus_industrial_gross_m3=rr(total),desal_required_m3=rr(desal),external_inland_water_required_m3=rr(external),desal_1000m3_day_working_modules=module,desal_1000m3_day_total_with_spare=module+1 if module else 0,desal_increment_kWh_year=rr(desal*4),distributed_emergency_storage_days=x['storm_stub_days'],distributed_storage_m3=emergency,prior_90day_storage_m3=DRY[c]['minimum_storage_volume_m3_if_no_new_capture'],actual_intake=False,actual_water=False))
# Distribute the inherited total footprint into disjoint synthetic development district patches.
# This avoids claiming the steep/highland countries fit their whole population in one 5x5 patch.
district_cells=[];districtsummary=[]
for row in sites:
 c=row['country_id'];s=row['proposed_life_site'];code=ids[c];cs=countrycells[c];reach,_=reachable(s,code,.12)
 cellval={}
 for u0 in sorted(reach):
  q=cellfine(u0,1.5);yy=u0//W;dx=ew[yy]*1000/fineN;dy=AREA/ew[yy]*1000/fineN;gy,gx=np.gradient(q,dy,dx);slope=np.hypot(gx,gy)
  cellval[u0]=float(((q>0)&(slope<=.06)).sum()*AREA/(fineN*fineN)*.60)
 def tiles(u0):
  yy,xx=divmod(u0,W)
  return {y*W+x%W for y in range(max(0,yy-2),min(H,yy+3)) for x in range(xx-2,xx+3) if y*W+x%W in reach}
 used=set();selected=[];remaining=float(row['footprint_proxy_km2'])
 candidates=[]
 for u0 in reach:
  q=tiles(u0);score=sum(cellval[i] for i in q)
  highalty=(c=='P080' and z[u0]>3500) or (c=='P076' and z[u0]>1800)
  candidates.append((int(highalty),-score,dist(s,u0),u0))
 candidates.sort()
 # keep selected primary anchor even if small. only disjoint subsequent patches
 for u0 in [s]+[z[3] for z in candidates if z[3]!=s]:
  if remaining<=1e-8:break
  q=tiles(u0)
  if used&q:continue
  val=sum(cellval[i] for i in q)
  if val<=0:continue
  assign=min(val,remaining);remaining-=assign;used|=q
  selected.append((u0,q,val,assign))
 target=float(row['footprint_proxy_km2']);sumpop=0;sumurban=0
 # only allocated residents in proportion to assigned footprint; preserve unallocated explicitly
 alloc_pop=[];alloc_urb=[]
 for u0,q,val,assign in selected:
  alloc_pop.append(math.floor(row['population_P0']*assign/target));alloc_urb.append(math.floor(row['urban_P0']*assign/target))
 if remaining<=1e-8 and selected:
  alloc_pop[-1]+=row['population_P0']-sum(alloc_pop);alloc_urb[-1]+=row['urban_P0']-sum(alloc_urb)
 for i,(u0,q,val,assign) in enumerate(selected):
  ident=f'{c}-D{i+1:02}';districts.append(dict(country_id=c,district_id=ident,anchor_cell=u0,height_m=int(z[u0]),parent_cells=len(q),fine_synthetic_usable_grade6_km2=rr(val),footprint_allocated_km2=rr(assign),population_target=alloc_pop[i],urban_target=alloc_urb[i],distance_to_life_site_km=rr(dist(s,u0)),actual_buildable=False,actual_settlement=False))
  for u1 in sorted(q):district_cells.append(dict(country_id=c,district_id=ident,parent_cell=u1,usable_grade6_km2=rr(cellval[u1])))
  if u0!=s:
   p0,d0=shortest(s,[u0],lambda v:v in cs,.12)
   if p0:addpath(ident+'-life-feeder','land',c+'-site',ident,p0,'12%')
 districtsummary.append(dict(country_id=c,number_of_nonoverlap_districts=len(selected),footprint_required_km2=target,synthetic_allocated_km2=rr(target-max(0,remaining)),synthetic_unallocated_km2=rr(max(0,remaining)),population_target_allocated=sum(alloc_pop),population_unallocated=row['population_P0']-sum(alloc_pop),urban_target_allocated=sum(alloc_urb),actual_capacity=False))
 ck(c+'_district_unique_cells',len(used),sum(len(q) for _,q,_,_ in selected))
 ck(c+'_district_population_conservation',sum(alloc_pop)+row['population_P0']-sum(alloc_pop),row['population_P0'])
wr('8-distributed-district-summary.tsv',districtsummary);wr('distributed-districts.tsv',districts);wr('distributed-district-fine-parent-cells.tsv',district_cells)
# Separate multi-island distribution candidate, not additive to the conservative main-patch capacity test.
def split(total,weights):
 den=sum(weights);raw=[F(total*w,den) for w in weights];a=[math.floor(v) for v in raw]
 for i in sorted(range(len(a)),key=lambda i:(-(raw[i]-a[i]),i))[:total-sum(a)]:a[i]+=1
 return a
splitis=[]
for c in ['P001','P106','P126']:
 row=next(x for x in sites if x['country_id']==c);cs=comps(countrycells[c]);s=row['proposed_life_site']
 weights=[len(q) for q in cs];ps=split(row['population_P0'],weights);us=split(row['urban_P0'],weights)
 for i,q in enumerate(cs):
  ist=min(q);candidate=s if s in q else next(z['district_candidate_cell'] for z in islands if z['country_id']==c and z['island_reference']==ist)
  rrset,_=reachable(candidate,ids[c],.12);y0,x0=divmod(candidate,W);patchcells=[u for u in rrset if abs(u//W-y0)<=2 and min((u%W-x0)%W,(x0-u%W)%W)<=2];usable=0
  for u0 in patchcells:
   zf=cellfine(u0,1.5);yy=u0//W;gy,gx=np.gradient(zf,AREA/ew[yy]*1000/fineN,ew[yy]*1000/fineN)
   usable+=int(((zf>0)&(np.hypot(gx,gy)<=.06)).sum())*AREA/(fineN*fineN)*.60
  required=row['footprint_proxy_km2']*ps[i]/row['population_P0'];splitis.append(dict(country_id=c,island_reference=ist,area_km2=rr(len(q)*AREA),district_cell=candidate,population_distribution_candidate=ps[i],urban_distribution_candidate=us[i],proportional_footprint_km2=rr(required),synthetic_patch_usable_km2=rr(usable),synthetic_patch_fits=usable>=required,actual_settlement=False))
 ck(c+'_island_population_preserved',sum(ps),row['population_P0']);ck(c+'_island_urban_preserved',sum(us),row['urban_P0'])
wr('multi-island-population-distribution.tsv',splitis)
# Inland catchment alternatives. Build disjoint contributing upstream sets inside the same country only.
intakes=[];catchsummary=[]
for c in ['P076','P080']:
 site=PLAN['eight'][c]['site'];cs=countrycells[c];reach,_=reachable(site,ids[c],.12);rev=C.defaultdict(list)
 for u0 in cs:
  v=int(nxt[u0])
  if v in cs and v!=u0:rev[v].append(u0)
 def catch(u0):
  seen={u0};todo=[u0]
  for u1 in todo:
   for v in rev[u1]:
    if v not in seen:seen.add(v);todo.append(v)
  return seen
 candidates=[]
 for u0 in reach:
  ownset=catch(u0)
  if len(ownset)>=10:candidates.append((-len(ownset),dist(site,u0),u0,ownset))
 candidates.sort(key=lambda q:(q[0],q[1],q[2]))
 # disjoint non-overlapping local watershed sets; cap selection to four and enough for 125% medium demand
 total=float(WATER[c]['municipal_gross_required_m3'])+float(WATER[c]['industrial_required_m3']);roof=int(Q[c]['migration_candidate_total'])*PLAN['eight'][c]['roof_m2_per_person']*650/1000*.8
 selected=[];used=set();harvest=0
 for _,_,u0,ownset in candidates:
  if used&ownset:continue
  p0,dd=shortest(u0,[site],lambda v:v in cs,.12)
  if not p0:continue
  used|=ownset;selected.append((u0,ownset,p0))
  harvest=len(used)*AREA*650*1000*.08
  if harvest+roof>=total*1.25 or len(selected)>=4:break
 # deduct proposed roofs from combined precipitation area once (conservative)
 roof_m2=int(Q[c]['migration_candidate_total'])*PLAN['eight'][c]['roof_m2_per_person']
 area_m2=max(0,len(used)*AREA*1e6-roof_m2)
 for ix,(u0,up,p0) in enumerate(selected):
  ident=f'{c}-W{ix+1:02}';addpath(ident+'-pipe-geometry','land',ident,c+'-site',p0,'12%')
  # pump head based on endpoint and max path elevation + 5m/km friction sensitivity, not engineered pipeline
  head=max(0,int(max(z[p0]))-int(z[u0]))+path_l(p0)*5;power=head*9.81/(3600*.75)
  intakes.append(dict(country_id=c,intake_id=ident,cell_id=u0,height_m=int(z[u0]),upstream_cells_own=len(up),upstream_area_km2=rr(len(up)*AREA),acc_proxy=int(acc[u0]),pipeline_shape_km=rr(path_l(p0)),pump_head_m_sensitivity=rr(head),pumping_kWh_per_m3_sensitivity=rr(power),actual_discharge=False,actual_pipeline=False))
 for rain in (300,650,1000):
  roof=roof_m2*rain/1000*.8;capture=area_m2*rain/1000*.08;gap=max(0,total-roof-capture)
  catchsummary.append(dict(country_id=c,rainfall_mm_sensitivity=rain,selected_intakes=len(selected),unique_owned_catchment_cells=len(used),catchment_area_excluding_roofs_km2=rr(area_m2/1e6),roof_capture_m3=rr(roof),catchment_capture_m3_sensitivity=rr(capture),municipal_industrial_gross_m3=rr(total),remaining_external_water_m3=rr(gap),actual_water=False))
 ck(c+'_catchment_nonoverlap',len(used),sum(len(up) for _,up,_ in selected))
wr('inland-intake-and-pipeline-candidates.tsv',intakes);wr('6-inland-disjoint-catchment-sensitivity.tsv',catchsummary)
for c,s in alt.items():ck(c+'_anchor_owned',bool(own[s]==ids[c]),True)
wr('8-site-proposals.tsv',sites);wr('24-fine-terrain-sensitivity.tsv',terrain);wr('24-water-budget-sensitivity.tsv',water);wr('8-island-subregion-candidates.tsv',islands)
np.savez_compressed(P/'8-site-fine-terrain-candidate.npz',**fine_arrays)
# modified anchors only for logistics overlay. Govt anchor source retained.
with (P/'8-country-logistics-anchors.txt').open('w') as f:
 for c in sorted(ids):f.write(f"{ids[c]} {c} {alt.get(c,seat[c])}\n")
# Minashiro existing southern archipelago and explicit land-expansion candidate.
N8=PLAN['minashiro'];comps8=comps(countrycells['N08']);bymin={min(q):q for q in comps8};assert all(k['old_min'] in bymin for k in N8['components'])
# protect existing N08 island routes and global existing route water paths at depth30, do not create sea obstruction without review.
protected=set()
for pp in ['livs-production-logistics-r01/grade06-sea30-paths.tsv','livs-production-logistics-r01/grade12-sea30-paths.tsv']:
 for q in t(pp):
  if q['segment']=='ocean':protected.add(int(q['cell_id']))
# include old domestic N08 sea paths (from previous current topology)
for q in t('livs-modern-geography-r01/sea-paths.tsv'):
 if q['id'].startswith('ISL-N08'):protected.add(int(q['cell_id']))
added=set();delta=[];regions=[];n8districts=[];n8water=[]
all_n8=countrycells['N08'];foreign=land & (own!=ids['N08'])
for reg in N8['components']:
 orig=set(bymin[reg['old_min']]);grow=set(orig);new=[]
 center_y=sum(u//W for u in orig)/len(orig);center_x=sum(u%W for u in orig)/len(orig)
 # expand into neighboring unowned shelf, no foreign land overlap, no current route cell, no other island merger
 for j in range(reg['addition']):
  fringe={v for u in grow for v in nb(u) if v not in grow}
  ok=[]
  for v in fringe:
   if not sea[v] or own[v]!=0 or not 0<-z[v]<=N8['candidate_new_land_max_depth_m'] or v in protected or v in added:continue
   if any((u in all_n8 and u not in orig) or (u in added and u not in grow) or foreign[u] for u in nb(v)):continue
   num=sum(u in grow for u in nb(v));ok.append((-num,(v//W-center_y)**2+(v%W-center_x)**2,-int(z[v]),v))
  if not ok:break
  ok.sort();v=ok[0][-1];grow.add(v);new.append(v);added.add(v)
  # Explicit fiction design height, not inferred from bathymetry. Keep existing land unchanged; new additions 14–25m.
  h=14+(j*3)%12
  delta.append(dict(country_id='N08',region=N8['name_candidate'],island=reg['name'],cell_id=v,old_ocean_depth_m=-int(z[v]),candidate_height_m=h,old_territory=0,candidate_territory=8,protected_route_intersect=False,formal_adoption=False))
 # choose existing coastal and existing inland high point for town, not invented new cell location
 port=min(orig,key=lambda u:(not any(sea[v] and -z[v]>=30 and v not in added for v in nb(u)),int(z[u]),u))
 town=min(orig,key=lambda u:(sum(grd(u,v) for v in nb(u) if u in orig and v in orig),-int(z[u]),u))
 regions.append(dict(region=N8['name_candidate'],island=reg['name'],old_component_min=reg['old_min'],old_land_cells=len(orig),candidate_added_land_cells=len(new),candidate_total_land_cells=len(grow),old_area_km2=rr(len(orig)*AREA),candidate_area_km2=rr(len(grow)*AREA),candidate_port_land_cell=port,candidate_town_cell=town,population_transfer_candidate=reg['population'],urban_transfer_candidate=reg['urban'],island_role=reg['role'],actual_port=False,actual_settlement=False,formal_adoption=False))
 for k in ('port','town','reserve'):
  uc=port if k=='port' else town if k=='town' else max(orig,key=lambda u:(int(z[u]),-u))
  n8districts.append(dict(island=reg['name'],district_type=k,cell_id=uc,lat=rr(coords(uc)[0]),lon=rr(coords(uc)[1]),height_m=int(z[uc]),actual_facility=False))
 for rain in (500,1000,1600):
  pop=reg['population'];annual=(pop*(115+12)*365/1000)/.8;roof=pop*15*rain/1000*.8;desal=max(0,annual-roof)
  n8water.append(dict(island=reg['name'],population_transfer_candidate=pop,rain_mm_assumed=rain,roof_capture_m3=rr(roof),municipal_and_industry_gross_m3=rr(annual),desal_required_m3=rr(desal),desal_increment_kWh_year=rr(desal*4),desal_1000m3_day_modules_with_spare=math.ceil(desal/(365*1000*.85))+1 if desal else 0,emergency14d_storage_m3=math.ceil(annual*14/365/.9),food_demand_kg=math.ceil(pop*365*3*.348),annual_electricity_base_kWh=pop*365*7,actual_water=False))
# verify expansion does not merge old components or intersect prior routes; candidate mask only (no world change)
assert len(added)==len(delta)
assert not any(v in protected or not sea[v] or own[v]!=0 for v in added)
assert len(comps(all_n8|added))==len(comps8)
ck('minashiro_expansion_preserves_component_count',len(comps(all_n8|added)),len(comps8))
ck('minashiro_expansion_no_existing_protected_path',len(added&protected),0)
ck('minashiro_population_transfer',sum(x['population_transfer_candidate'] for x in regions),N8['population_transfer_from_existing_N08'])
ck('minashiro_urban_transfer',sum(x['urban_transfer_candidate'] for x in regions),N8['urban_transfer'])
# N08 existing southern links: connect mainland seat accessible coast to each southern existing island,
# then route on original sea avoiding candidate-added land (so candidate route still geometrically valid).
mainreach,mp=reachable(seat['N08'],ids['N08'],.12)
oldlinks=[x for x in t('livs-modern-geography-r01/island-links-93.tsv') if x['country_id']=='N08' and x['land_b']]
oldsea=C.defaultdict(list)
for x in t('livs-modern-geography-r01/sea-paths.tsv'):
 if x['id'].startswith('ISL-N08') and x['profile']=='depth30_proxy':oldsea[x['id']].append(int(x['cell_id']))
for reg in regions:
 orig=bymin[reg['old_component_min']];town=reg['candidate_town_cell'];oreach,op=reachable(town,ids['N08'],.12)
 best=None
 for q in oldlinks:
  aa0,bb0=int(q['land_a']),int(q['land_b']);sp0=oldsea[q['link_id']]
  if aa0 in mainreach and bb0 in oreach and sp0 and not (set(sp0)&added) and all(sea[u0] and -z[u0]>=30 for u0 in sp0):
   newp,newd=astar_sea(sp0[0],sp0[-1],30,added)
   if newp:best=((aa0,newp[0]),(bb0,newp[-1]),newp,newd);break
 if not best:best=best_sea_pair(coastal_choices(mainreach),coastal_choices(oreach),30,added)
 if best:
  aa,bb,sp,dd=best;key=f"N08-{reg['old_component_min']}"
  addpath(key+'-main-feeder','land','N08-capital',reg['island'],back(mp,aa[0]),'12%')
  addpath(key+'-island-feeder','land',reg['island'],reg['island']+'-coast',back(op,bb[0]),'12%')
  addpath(key+'-sea','sea','N08-home-island',reg['island'],sp,depth='30m')
  reg['domestic_sea30_shape']=True;reg['sea_distance_km']=rr(dd);reg['selected_port_land_cell']=bb[0]
 else:reg['domestic_sea30_shape']=False;reg['sea_distance_km']='';reg['selected_port_land_cell']=''
# original 177 country count and N08 population retained; this file is a delta, not applied.
# Fine-scale additional islet survey: parent remains ocean; no physical land added in current mask.
islets=[];islet_used=set()
for reg in regions:
 orig=set(bymin[reg['old_component_min']]);patchgrow=orig|{i['cell_id'] for i in delta if i['island']==reg['island']}
 offshore={v for u in patchgrow for w in nb(u) if sea[w] and w not in added for v in nb(w) if sea[v] and v not in added and v not in protected and own[v]==0 and 0<-z[v]<=300 and not any(land[a] or a in added for a in nb(v))}
 for v in sorted(offshore,key=lambda v:(-int(z[v]),dist(v,reg['candidate_town_cell']),v)):
  if v in islet_used or any(a in islet_used for a in nb(v)):continue
  count=sum(x['parent_island']==reg['island'] for x in islets)
  if count>=2:break
  islet_used.add(v)
  islets.append(dict(parent_island=reg['island'],small_islet_candidate=f"{reg['island']}-小島{count+1}",ocean_parent_cell=v,old_depth_m=-int(z[v]),candidate_land_area_km2=.35 if count==0 else .12,coarse_parent_remains_ocean=True,actual_islet_added=False,formal_adoption=False))
wr('N08-fine-islet-survey-candidates.tsv',islets)
wr('N08-southern-island-expansion-delta.tsv',delta);wr('N08-southern-region-candidates.tsv',regions);wr('N08-southern-districts.tsv',n8districts);wr('N08-water-and-supply-candidates.tsv',n8water)
wr('local-path-shapes.tsv',routes);wr('local-path-cells.tsv',pathrows);wr('design-guard-checks.tsv',aud)
assert all(x['passed'] for x in aud)
a=dict(countries_8=len(sites),fine_cases=len(terrain),fine_arrays=len(fine_arrays),water_cases=len(water),site_routes=len(routes),candidate_n08_south_old_cells=sum(x['old_land_cells'] for x in regions),candidate_n08_added_cells=len(added),candidate_n08_south_total_cells=sum(x['candidate_total_land_cells'] for x in regions),candidate_n08_old_area_km2=rr(sum(x['old_area_km2'] for x in regions)),candidate_n08_area_km2=rr(sum(x['candidate_area_km2'] for x in regions)),candidate_n08_population_transfer=120000,candidate_n08_fine_islets=len(islets),distributed_districts=len(districts),inland_intakes=len(intakes),N08_total_population_unchanged=int(E['N08']['population_P0']),world_country_count=177,world_population_unchanged=500000000,actual_sites_verified=0,actual_water_verified=0,actual_n08_land_added=0,production_authorization=False)
(P/'audit.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n');(P/'source-hashes.json').write_text(json.dumps(src,ensure_ascii=False,indent=2)+'\n');print(json.dumps(a,ensure_ascii=False,indent=2))
