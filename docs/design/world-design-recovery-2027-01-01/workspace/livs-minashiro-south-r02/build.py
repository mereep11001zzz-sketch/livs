from pathlib import Path
import numpy as np,csv,json,math,collections as C,hashlib
from scipy.ndimage import label
P=Path(__file__).resolve().parent; B=P.parent; old=B/'livs-eight-sites-minashiro-r01'
def read(path):return list(csv.DictReader(path.open(encoding='utf-8-sig'),delimiter='\t'))
def write(name,rows):
 with (P/name).open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
fpath=B/'livs-modern-geography-r01/Hstrict-exact-geography.npz';opath=B/'livs-history-society-r05/geo-source/territory.npz';f=np.load(fpath);o=np.load(opath)
H,W=1500,3000; A=4*math.pi*1250**2/H/W
z0=f['z'];l0=f['land'].astype(bool);s0=f['sea'].astype(bool);o0=o['territorial_index_candidate'];z=z0.copy();land=l0.copy();sea=s0.copy();own=o0.copy()
def nb(u):
 y,x=divmod(u,W)
 return [v for v in [u-W if y else -1,u+W if y<H-1 else -1,y*W+(x-1)%W,y*W+(x+1)%W] if v>=0]
def comps(mask):
 # N08 does not touch longitude seam
 ids,n=label(mask);return ids,n
delta=read(old/'N08-southern-island-expansion-delta.tsv');regs=read(old/'N08-southern-region-candidates.tsv');ids={int(r['cell_id']) for r in delta}
protect=set()
for fp in [B/'livs-production-logistics-r01/grade06-sea30-paths.tsv',B/'livs-production-logistics-r01/grade12-sea30-paths.tsv',old/'overlay-grade12-sea0-paths.tsv',old/'overlay-grade12-sea30-paths.tsv']:
 for row in read(fp):
  if row['segment']=='ocean':protect.add(int(row['cell_id']))
for row in read(B/'livs-modern-geography-r01/sea-paths.tsv'):
 if row['id'].startswith('ISL-N08'):protect.add(int(row['cell_id']))
for row in read(old/'local-path-cells.tsv'):
 if row['mode']=='sea':protect.add(int(row['cell_id']))
assert len(ids)==32 and not ids&protect
for row in delta:
 u=int(row['cell_id']);assert s0.flat[u] and o0.flat[u]==0 and z0.flat[u]==-int(row['old_ocean_depth_m'])
 z.flat[u]=int(row['candidate_height_m']);land.flat[u]=True;sea.flat[u]=False;own.flat[u]=8
 row['formal_adoption']=True
write('adopted-land-delta.tsv',delta)
# Bounded shelf: no protected shipping cells changed, no pre-existing land changed.
# New coast has a 1/2-cell offshore shelf proposal, not continental-rock simulation.
shelf={}; seen=set(ids); fringe=set(ids)
for k,maxdepth in [(1,85),(2,155)]:
 fringe={v for u in fringe for v in nb(u) if v not in seen};seen|=fringe
 for v in sorted(fringe):
  if sea.flat[v] and own.flat[v]==0 and v not in protect and z.flat[v]<-maxdepth:
   shelf[v]=dict(cell_id=v,old_depth_m=-int(z.flat[v]),revised_depth_m=maxdepth,distance_ring=k,qualification='synthetic_shelf_not_geology')
   z.flat[v]=-maxdepth
write('shelf-depth-delta.tsv',list(shelf.values()))
assert np.array_equal(own[(o0!=8)&(o0!=0)],o0[(o0!=8)&(o0!=0)])
assert np.array_equal(l0 & ~land,np.zeros_like(land));assert int(land.sum()-l0.sum())==32
lab0,n0=comps(o0==8); lab,n=comps(own==8);assert n==n0==7
region_masks={};stats=[];drain=[]
for r in regs:
 name=r['island'];u=int(r['old_component_min']);cells=set(np.flatnonzero(lab==lab.flat[u]));assert len(cells)==int(r['candidate_total_land_cells']);region_masks[name]=cells
 # multi-source path to nearest sea outlet with priority flood, strictly decreasing filled level/rank.
 import heapq
 pq=[]; visited={};parents={};rank={}
 for v in sorted(cells):
  waters=[w for w in nb(v) if sea.flat[w]]
  if waters:
   w=min(waters,key=lambda x:(-int(z.flat[x]),x));visited[v]=float(z.flat[v]);parents[v]=w;heapq.heappush(pq,(visited[v],v))
 while pq:
  h,v=heapq.heappop(pq);rank[v]=len(rank)
  for w in sorted(nb(v)):
   if w in cells and w not in visited:
    visited[w]=max(float(z.flat[w]),h+0.001);parents[w]=v;heapq.heappush(pq,(visited[w],w))
 assert len(visited)==len(cells)
 for v in sorted(cells):
  w=parents[v];assert sea.flat[w] or rank[w]<rank[v];drain.append(dict(island=name,cell=v,height_m=int(z.flat[v]),filled_height_m=round(visited[v],3),drains_to=w,outlet=bool(sea.flat[w]),rank=rank[v]))
 pop=int(r['population_transfer_candidate']); urban=int(r['urban_transfer_candidate']);port=int(r['selected_port_land_cell']);town=int(r['candidate_town_cell'])
 assert port in cells and town in cells and any(sea.flat[v] and -z.flat[v]>=30 for v in nb(port))
 stats.append(dict(island=name,cells=len(cells),area_km2=round(len(cells)*A,6),population=pop,urban=urban,rural=pop-urban,density_per_km2=round(pop/(len(cells)*A),1),low_m=min(z.flat[v] for v in cells),high_m=max(z.flat[v] for v in cells),town_cell=town,port_cell=port,outlets=sum(sea.flat[parents[v]] for v in cells),role=r['island_role']))
write('island-design.tsv',stats);write('island-drainage-design.tsv',drain)
# Fine islets at 256x256: exact target area to nearest pixel. Coast distance shape uses radial profile; surrounding parent remains ocean.
F=256; yy,xx=np.indices((F,F));islet_arrays={};isletrows=[];names=['碧灯島','白砂島','渡汐島','風見小島','小珊島','潮ノ瀬']
used_islets=set()
for i,r in enumerate(read(old/'N08-fine-islet-survey-candidates.tsv')):
 old_u=int(r['ocean_parent_cell']);u=old_u
 def ok(v):return sea.flat[v] and own.flat[v]==0 and v not in protect and v not in used_islets and -300<=z.flat[v]<0 and not any(land.flat[w] or w in used_islets for w in nb(v))
 if not ok(u):
  around={u};visited={u}
  for step in range(1,6):
   around={v for w in around for v in nb(w)}-visited;visited|=around
   good=sorted(v for v in around if ok(v))
   if good:u=good[0];break
 assert ok(u);used_islets.add(u)
 target=float(r['candidate_land_area_km2']);num=round(target/A*F*F); cy,cx=127.5,127.5
 aspect=[1.35,1.65,1.15,1.85,1.08,1.48][i];ang=[.3,1.2,-.45,.8,-.7,.1][i];X=(xx-cx)*math.cos(ang)+(yy-cy)*math.sin(ang);Y=-(xx-cx)*math.sin(ang)+(yy-cy)*math.cos(ang);theta=np.arctan2(Y*aspect,X/aspect);rad=np.hypot(X/aspect,Y*aspect)/(1+.13*np.cos(3*theta+i)+.08*np.sin(5*theta-i));mask=np.zeros((F,F),bool);mask.flat[np.argsort(rad.ravel(),kind='stable')[:num]]=True
 # radial shore-shelf profile blend to parent depth on outer edges, land 1–22m, underwater slopes.
 from scipy.ndimage import distance_transform_edt
 d=distance_transform_edt(~mask);dland=distance_transform_edt(mask)
 edge=np.minimum.reduce([xx,yy,F-1-xx,F-1-yy]);depth=np.maximum(-1-2.0*d,float(z.flat[u])) # limit depth below at boundary
 depth=np.maximum(depth,float(z.flat[u]));depth=np.where(edge<2,float(z.flat[u]),depth)
 terrain=np.where(mask,1+21*dland/max(dland.max(),1),depth).astype('float32')
 assert np.all(terrain[mask]>0) and np.all(terrain[~mask]<0);assert label(mask)[1]==1;assert not mask[[0,-1],:].any() and not mask[:,[0,-1]].any()
 islet_arrays[f'islet_{i+1}_land']=mask;islet_arrays[f'islet_{i+1}_elev']=terrain
 isletrows.append(dict(name=names[i],parent_island=r['parent_island'],parent_cell=u,original_parent_cell=old_u,relocated_from_route_conflict=u!=old_u,land_pixels=num,area_km2=round(num*A/F/F,8),target_km2=target,area_error_km2=round(num*A/F/F-target,8),coarse_parent='ocean_mixed_fine_tile',permanent_population=0,role=['観察・海鳥','砂浜・日帰り','漁業交流','灯標・観察','保全・研究','潮間帯体験'][i],formal_design=True,actual_ecology=False))
write('fine-islets.tsv',isletrows);np.savez_compressed(P/'fine-islet-geography.npz',**islet_arrays)
# Save separate independent map revision (no legacy hydrology arrays attached).
np.savez_compressed(P/'N08-geography-design-r02.npz',z=z,land=land,sea=sea,territory=own,lake=f['lake'])
# Climate design scenarios per month; user-approved calendar, climatology targets not measured or solved.
days=[31,28,31,30,31,30,31,31,30,31,30,31]
temp=[17.5,18,19.5,22,24.5,26.5,28.5,28.5,27,24.5,22,19]
rain=[82,90,115,141,185,230,124,207,202,131,93,100]
sst=[20,20,21,22,24,26,28,29,28,26,24,22]
clim=[];water=[];facility=[];seasons=['冬','冬','春','春','春','夏','夏','夏','秋','秋','秋','冬']
for i,st in enumerate(stats):
 pop=st['population'];gross=pop*(115+12)*365/1000/.8
 for m,n in enumerate(days):
  # south sea moderated differences only, explicit assumed profile; hurricane weather independent.
  factor=[1,0.96,1.04][i];tt=temp[m]+i*.25;ss=sst[m]+i*.25;rr=rain[m]*factor
  clim.append(dict(island=st['island'],month=m+1,days=n,season=seasons[m],air_C=round(tt,2),sea_C=round(ss,2),rain_mm=round(rr,2),storm_sensitivity='high' if m in (5,6,7,8,9) else 'normal',reef_temperature_screen='candidate' if 18<=ss<=30 else 'stress',verified_climate=False))
 for profile,scale in [('dry',.55),('nominal',1),('wet',1.3)]:
  annualrain=sum(rain)*[1,.96,1.04][i]*scale;roof=pop*15*annualrain/1000*.8
  demand=gross/365;desal=max(0,gross-roof);modules=math.ceil(demand/850)+1 # no rain month, N-1 at 85%
  emergency=math.ceil(demand*14/.9);drought=90
  # scenario no rain 90d; require one module out plus 85% others; recovery design, not actual.
  supply=(modules-1)*850;assert supply>=demand
  water.append(dict(island=st['island'],profile=profile,rain_mm=round(annualrain,2),gross_m3_year=round(gross,1),captured_roof_m3_year=round(roof,1),desal_m3_year=round(desal,1),desal_energy_kWh=round(desal*4),design_1000m3d_modules=modules,N_minus_1_supply_m3_day=supply,demand_m3_day=round(demand,1),storage_14d_m3=emergency,zero_rain_90d_deficit_m3=round(max(0,demand-supply)*drought),actual_source=False))
 # Facility counts capacities as targets; education/health/services differ by island.
 facility.append(dict(island=st['island'],town=['汐庭市','綾瀬町','珊汐町'][i],primary_schools=math.ceil(pop*.085/360),secondary_schools=math.ceil(pop*.055/480),hospital_beds=math.ceil(pop*.0045),clinic_target=math.ceil(pop/12500),food_t_year=round(pop*365*3*.348/1000,2),food_t_day=round(pop*3*.348/1000,2),food_14d_t=round(pop*3*.348*14/1000,2),power_base_MWh_day=round(pop*7/1000,1),reserve_desal_MWh_day=round(gross/365*4/1000,2),actual_capacity=False))
write('monthly-climate-design.tsv',clim);write('water-resilience.tsv',water);write('facility-and-supply-targets.tsv',facility)
# route guards check all prior protected coordinates retain ocean depth when they originally were ocean
assert all(not s0.flat[u] or sea.flat[u] and z.flat[u]==z0.flat[u] for u in protect)
audit=dict(approval='B_2027-01-01T02:03:47+09:00',old_map_sha256=sha(fpath),old_territory_sha256=sha(opath),old_N08_cells=int((o0==8).sum()),new_N08_cells=int((own==8).sum()),old_land_cells=int(l0.sum()),new_land_cells=int(land.sum()),new_coarse_land=32,other_country_territory_changes=0,protected_cells_checked=len(protect),shelf_depth_changes=len(shelf),N08_components=int(lab.max()),island_area_km2=round(sum(s['area_km2'] for s in stats),6),fine_island_km2=round(sum(s['area_km2'] for s in isletrows),6),population=120000,N08_population=6404209,N08_other_population=6284209,urban_population=85000,N08_urban_total=4859026,world_population=500000000,world_urban=350000000,country_count=177,local_drainage_cells=len(drain),world_climate_verified=False,world_hydrology_recomputed=False,actual_facilities=False,production_authorization=False)
(P/'audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(audit,ensure_ascii=False))
