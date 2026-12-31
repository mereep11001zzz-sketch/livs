from pathlib import Path
import csv,math,collections as C,heapq,numpy as np
P=Path(__file__).resolve().parent;B=P.parent;S=B/'livs-minashiro-south-r02'
def t(p,d='\t'):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter=d))
def wr(n,rs):
 with (P/n).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rs)
f=np.load(S/'N08-geography-design-r02.npz');own=f['territory'].ravel();land=f['land'].ravel().astype(bool);sea=f['sea'].ravel().astype(bool);z=f['z'].ravel();H,W=1500,3000;R=1250;A=4*math.pi*R*R/H/W;HA=A*100
g=np.load(B/'livs-modern-geography-r01/Hstrict-exact-geography.npz');acc=g['acc'].ravel();out=g['out'].ravel()
lat=np.arcsin(1-2*(np.arange(H)+.5)/H);ew=2*R*np.arcsin(np.cos(lat)*np.sin(np.pi/W));ns=R*abs(np.diff(lat))
def xy(u):y,x=divmod(u,W);return math.degrees(lat[y]),(x+.5)*360/W-180
def nb(u):
 y,x=divmod(u,W)
 return [v for v in [y*W+(x+1)%W,y*W+(x-1)%W,u-W if y else -1,u+W if y<H-1 else -1] if v>=0]
def step(u,v):y,x=divmod(u,W);yy,xx=divmod(v,W);return ew[y] if y==yy else ns[min(y,yy)]
def grade(a,b):return abs(int(z[a])-int(z[b]))/(step(a,b)*1000)
def dijkstra(allowed,starts):
 dist={};origin={};prev={};heap=[]
 for i,u in enumerate(starts):dist[u]=0.;origin[u]=i;prev[u]=-1;heapq.heappush(heap,(0.,i,u))
 while heap:
  d,i,u=heapq.heappop(heap)
  if d>dist[u]+1e-10 or origin[u]!=i:continue
  for v in nb(u):
   if v not in allowed or grade(u,v)>.12:continue
   nd=d+step(u,v)
   if nd<dist.get(v,float('inf'))-1e-10:
    dist[v]=nd;origin[v]=i;prev[v]=u;heapq.heappush(heap,(nd,i,v))
 return dist,origin,prev
def path(prev,u):
 a=[u]
 while prev[u]!=-1:u=prev[u];a.append(u)
 return a
hubs=t(B/'livs-pre2-world-reference-r01/source/hub.csv',',');countries=t(B/'livs-country-specific-r01/source/conditions.csv',',');cross={r['country_id']:r for r in t(B/'livs-history-society-r05/geo-177-crosswalk.tsv')}
plan=[r for r in t(P/'trade-investment-target/priority-country-scenario-summary.tsv') if r['case']=='TRADE25_SOURCE25'];month=[r for r in t(P/'trade-investment-target/priority-monthly-land-water-animal.tsv') if r['case']=='TRADE25_SOURCE25'];hrows=[];cells=[];route=[];waterrows=[];audit=[];ice=[];masks={}
for c in ['N06','N03']:
 i=int(cross[c]['stable_grid_index']);allowed=set(map(int,np.flatnonzero(own==i)));rr=next(r for r in countries if r['country_id']==c)
 hh=[r for r in hubs if r['country_id']==c];chosen=[];hs=[]
 for r in hh:
  source=int(r['W105_cell_id']);replacement=r['W122_service_candidate_cell'];u=int(replacement) if replacement and int(replacement) in allowed else source
  if u in allowed and u not in chosen:chosen.append(u);hs.append(r)
 assert chosen;dist,which,prev=dijkstra(allowed,chosen);print(c,'reached',len(dist),'country cells',len(allowed),flush=True)
 group=C.defaultdict(list)
 for u,d in dist.items():group[which[u]].append(u)
 # reserve previous urban footprint proxy across hub catchments proportional to prior assigned urban population, no modification of actual buildings.
 pops=np.array([int(r['W105_assigned_urban_candidate']) for r in hs],float);pops/=pops.sum();reserve=set()
 for j,q in group.items():
  target=math.ceil(float(rr['footprint_proxy_km2'])*pops[j]/A);qsort=sorted(q,key=lambda u:(dist[u],u));reserve.update(qsort[:target])
 # Eligible grade6 screen: all owned adjacent land slopes <=6%, keep only reachable, and out of urban reserve.
 elig=[]
 for u,d in dist.items():
  if u in reserve:continue
  adj=[v for v in nb(u) if v in allowed]
  if adj and max(grade(u,v) for v in adj)<=.06:elig.append(u)
 # Compare fractional coarse land envelopes at 50/60/70%; choose 60% sensitivity if enough, otherwise preserve actual deficit.
 r=next(r for r in plan if r['country_id']==c);rmonth=[x for x in month if x['country_id']==c];peak=max(rmonth,key=lambda x:float(x['land_total_ha']));need=float(peak['land_total_ha'])
 avail={s:len(elig)*HA*s for s in (.5,.6,.7)}
 # Keep 60% land-per-cell cap; choose compact accessible cells near current hubs; weak score prefers water network proxies only, not actual water.
 sortedcells=sorted(elig,key=lambda u:(dist[u]+(0 if int(acc[u])>=100 else 3),-int(acc[u]),u));left=need;assignment={};area_by=C.Counter()
 for u in sortedcells:
  if left<=1e-8:break
  a=min(left,HA*.6);assignment[u]=a;area_by[which[u]]+=a;left-=a
 # Allocate physical envelope roles per cell fraction using peak month resource budget, poultry closest, other roles remain distinct.
 roles=[('poultry_facility',float(peak['new_poultry_area_ha'])),('retained_livestock',float(peak['retained_herd_area_ha'])),('feed_crop_peak',float(peak['feed_crop_area_ha'])),('human_food_peak',float(peak['human_crop_reserved_ha']))]
 shares={k:v/need for k,v in roles};assert abs(sum(v for k,v in roles)-need)<.01
 # Allocate priority poultry to nearest hub cells, then retained herd, human crops, feed fields; no overlapping fractions.
 remaining=assignment.copy();rolemap=C.defaultdict(C.Counter)
 for k,target in roles:
  for u in sorted(remaining,key=lambda v:(dist[v],v),reverse=False):
   if target<=1e-7:break
   if remaining[u]<=0:continue
   a=min(target,remaining[u]);rolemap[u][k]+=a;remaining[u]-=a;target-=a
 # aggregate and save, verify exact area sum and route per occupied hub
 byhub=C.defaultdict(list)
 for u,a in assignment.items():
  byhub[which[u]].append(u);l,o=xy(u)
  cells.append(dict(country_id=c,cell_id=u,hub_id=hs[which[u]]['hub_id'],latitude=round(l,7),longitude=round(o,7),height_m=int(z[u]),watershed_outlet_id=int(out[u]),legacy_upstream_cells=int(acc[u]),hub_grade12_path_km=round(dist[u],5),allocated_total_ha=round(a,6),poultry_area_ha=round(rolemap[u]['poultry_facility'],6),retained_herd_area_ha=round(rolemap[u]['retained_livestock'],6),feed_crop_area_ha=round(rolemap[u]['feed_crop_peak'],6),human_food_area_ha=round(rolemap[u]['human_food_peak'],6),actual_field=False))
  assert a<=HA*.6+1e-8 and abs(sum(rolemap[u].values())-a)<.02
 for j,u in enumerate(chosen):
  hp=hs[j];q=byhub[j];a=area_by[j];l,o=xy(u)
  # Candidate river/water intake within same domestic reachable catchment (no actual discharge).
  near=[v for v in group[j] if int(acc[v])>=100 and dist[v]<=40]
  intake=min(near,key=lambda v:(dist[v],-int(acc[v]),v)) if near else None
  coastal=[v for v in group[j] if dist[v]<=70 and any(sea[n] for n in nb(v))]
  coast=min(coastal,key=lambda v:(dist[v],int(z[v]),v)) if coastal else None
  maxdist=max([0.]+[dist[v] for v in q]);median=sorted(q,key=lambda v:dist[v])[len(q)//2] if q else u
  for kind,v in [('farm_mid',median),('farm_far',max(q,key=lambda v:dist[v]) if q else u),('water_intake',intake),('coastal_source',coast)]:
   if v is None:continue
   pp=path(prev,v);assert pp[-1]==u and all(x in allowed for x in pp)
   for a0,b0 in zip(pp,pp[1:]):assert b0 in nb(a0) and grade(a0,b0)<=.12+1e-10
   for seq,cc in enumerate(reversed(pp)):route.append(dict(country_id=c,hub_id=hp['hub_id'],route_kind=kind,seq=seq,cell_id=cc,actual_road_or_pipeline=False))
  # Existing hub candidate plus local cold throughput, area and demand. No actual building present.
  dmd=int(r['prior_animal_net_kg'])+int(r['prior_remaining_animal_gap_kg']);national_new=int(r['total_local_animal_candidate_kg']);sharep=a/max(need-left,1)
  local_prod=national_new*sharep;local_demand=dmd*pops[j];freeze_day=local_prod*.35/365;frozen_buffer=local_demand*.35*14/365
  cold_m3=frozen_buffer/450/.65;energy=freeze_day*365*.45+frozen_buffer*.0015*365
  hrows.append(dict(country_id=c,hub_id=hp['hub_id'],old_hub_cell=hp['W105_cell_id'],candidate_reference_cell=u,latitude=round(l,6),longitude=round(o,6),height_m=int(z[u]),urban_population_weight=round(pops[j],6),catchment_reachable_cells=len(group[j]),allocated_field_cells=len(q),allocated_peak_field_ha=round(a,3),max_field_to_hub_path_km=round(maxdist,4),max_road_physical_real_h=round(maxdist/70,4),max_road_world_days=round(maxdist/70/(185/60),4),candidate_freeze_kg_worldday=round(freeze_day,3),candidate_frozen_14d_stock_kg=round(frozen_buffer,3),candidate_frozen_warehouse_gross_m3=round(cold_m3,3),candidate_annual_cold_energy_kWh=round(energy,3),actual_hub_road=False))
  waterrows.append(dict(country_id=c,hub_id=hp['hub_id'],candidate_intake_cell=intake if intake is not None else '',intake_path_km=round(dist[intake],5) if intake is not None else '',legacy_upstream_cells=int(acc[intake]) if intake is not None else '',basin_outlet_id=int(out[intake]) if intake is not None else '',candidate_coastal_source_cell=coast if coast is not None else '',coastal_path_km=round(dist[coast],5) if coast is not None else '',coastal_static_head_m=max(0,int(z[u])-int(z[coast])) if coast is not None else '',actual_water_discharge_or_pipe=False))
 # Source water required for SOURCE25 scenario: split daily peak across coastal hubs by urban weight, module 1000m3/day @85%. Conditional only.
 ww=[q for q in waterrows if q['country_id']==c and q['candidate_coastal_source_cell']!=''];peakwater=float(r['extra_source_peak_m3_day']);annualwater=float(r['annual_conditional_extra_source_m3'])
 if peakwater:
  assert ww
  totalp=sum(float(next(h['urban_population_weight'] for h in hrows if h['country_id']==c and h['hub_id']==v['hub_id'])) for v in ww)
  for v in ww:
   share=float(next(h['urban_population_weight'] for h in hrows if h['country_id']==c and h['hub_id']==v['hub_id']))/totalp;pd=peakwater*share;av=annualwater*share;head=float(v['coastal_static_head_m']);pumph=9.81*head/3600/.75
   ice.append(dict(country_id=c,hub_id=v['hub_id'],coastal_source_cell=v['candidate_coastal_source_cell'],peak_new_source_m3_day=round(pd,3),conditional_1000m3d_modules_Nminus1=math.ceil(pd/850)+1,annual_new_source_m3=round(av,3),desal_energy_kWh=round(av*4),static_head_pump_kWh=round(av*pumph,3),pipeline_candidate_path_km=v['coastal_path_km'],actual_desal_or_pipeline=False))
 audit.append(dict(country_id=c,required_peak_field_ha=round(need,4),coarse_eligible_cells=len(elig),urban_reserved_cells=len(reserve),reachable_cells=len(dist),capacity_at_50pct_ha=round(avail[.5],4),capacity_at_60pct_ha=round(avail[.6],4),capacity_at_70pct_ha=round(avail[.7],4),allocated_envelope_ha=round(need-left,4),unassigned_ha=round(left,4),actual_crop_area=False))
 masks[c]=np.array(sorted(assignment),np.int32);print(audit[-1],flush=True)
wr('priority-geographic-field-envelope.tsv',cells);wr('priority-hub-cold-targets.tsv',hrows);wr('priority-water-source-candidates.tsv',waterrows);wr('priority-local-route-shapes.tsv',route);wr('N03-conditional-coastal-water-targets.tsv',ice);wr('geographic-envelope-audit.tsv',audit)
