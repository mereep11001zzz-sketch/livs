import csv,json,math,hashlib,collections
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
D=Path(__file__).resolve().parent
def read(p):return json.loads((D.parent/p).read_text())
def put(n,x):(D/n).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
src={
 'atlas':'world-minashiro-r01/effective-atlas-candidate.npz','population':'world-population-r01/population-grid.npz','urban':'world-cities-r01/urban-grid.npz','food':'world-food-r01/food-land-comparison.npz','civilization':'world-civilization-r01/civilization-review.json','history':'world-history-r01/history-review.json','island_nature':'world-minashiro-r01/nature-patch.npz','countries':'world-cities-r01/countries.tsv'}
hashes={k:hashlib.sha256((D.parent/p).read_bytes()).hexdigest() for k,p in src.items()}
idx=read('world-borders-r01/atlas-review.json')['id_grid_index']
a=np.load(D.parent/src['atlas'])['territorial_index'];p=np.load(D.parent/src['population'])['population'];u=np.load(D.parent/src['urban'])['urban_population'];r=p-u
f=np.load(D.parent/src['food']);bits=f['eligibility_bits'];prior=f['exclusive_candidate_use'];forest=f['forest_context_survey_only'].astype(bool)
known_survey=(bits>0)|forest
H,W=a.shape;R=1250;AREA=4*math.pi*R*R/(H*W);UNITS=1000;unit_m2=AREA*1e6/UNITS
valid=(a>0)&(a<173)
assert p.sum()==500000000 and u.sum()==350000000 and r.sum()==150000000 and np.all(r>=0)
assert not np.any(p[~valid]) and not np.any(u[~valid]) and not np.any(known_survey&~valid)
# Exact retained Minashiro local water overlay as exclusion; elsewhere the full prior hydrology layer
# was not saved with the fixed repository, so no assertion of world-wide dry land.
n=np.load(D.parent/src['island_nature']);y0,y1,x0,x1=n['crop'];local=(slice(y0,y1),slice(x0,x1));water_known=np.zeros(a.shape,bool);water_known[local]=n['water_overlay']>0
assert not np.any(p[water_known])
forest_local=np.zeros(a.shape,bool);forest_local[local]=n['forest_potential']&n['island_mask']
forest_context=forest|forest_local
# All exact known data kept separate; land cover outside known inputs is unresolved.
# Spherical historical-proximity weight. Candidate ancient node dates and candidate exchange routes only.
civil=read(src['civilization']);hist=read(src['history'])
def vec(lonlat):
 a=np.radians(np.asarray(lonlat));lo,la=a[...,0],a[...,1]
 return np.stack([np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)],axis=-1)
xs=np.arange(600);ys=np.arange(300);xx,yy=np.meshgrid(xs,ys)
ll=np.stack([(xx+.5)*360/600-180,np.degrees(np.arcsin(1-(yy+.5)*2/300))],axis=-1)
V=vec(ll.reshape(-1,2))
nodes=civil['nodes'];N=np.array([x['lon_lat'] for x in nodes]);dn,ni=cKDTree(vec(N)).query(V)
node_dist=(2*R*np.arcsin(np.minimum(1,dn/2))).reshape(300,600);ni=ni.reshape(300,600)
dates={x['region_id']:x['time_relative_world_year'] for x in hist['events'] if x['event_id'].endswith('E2')}
route_dates={tuple(sorted(x['regions'])):x['time_relative_world_year'] for x in hist['exchange_events']}
points=[];dates_r=[]
for route in civil['routes']:
 key=tuple(sorted([route['a'],route['b']]))
 if key in route_dates:
  for point in route['points']:points.append(point);dates_r.append(route_dates[key])
dr,ri=cKDTree(vec(points)).query(V)
route_dist=(2*R*np.arcsin(np.minimum(1,dr/2))).reshape(300,600);ri=ri.reshape(300,600)
proximity=.6*np.exp(-node_dist/100)+.4*np.exp(-route_dist/65)
def stage(year):
 for i,per in enumerate(hist['periods']):
  if per['span'][0]<=year<per['span'][1]:return i
 return 6
early=np.array([stage(dates[x['id']]) for x in nodes],np.uint8)[ni]
route_stage=np.array([stage(y) for y in dates_r],np.uint8)[ri]
stage_c=np.where(node_dist<=100,early,np.where(route_dist<=65,route_stage,6)).astype(np.uint8)
# A historical proximity index is not an observed or simulated historical population.
history=np.repeat(np.repeat(proximity.astype(np.float32),5,axis=0),5,axis=1)
stage_full=np.repeat(np.repeat(stage_c,5,axis=0),5,axis=1)
PF=p.ravel();UF=u.ravel();TF=a.ravel();hf=history.ravel()
validf=valid.ravel();wf=water_known.ravel();ef=(bits>0).ravel();ff=forest.ravel();fcf=forest_context.ravel();pre=prior.ravel();bf=bits.ravel()
# Use one-thousandth cell fractions; urban and rural demand for footprint, not actual zoning.
# Per-country balanced rounding makes target area reproducible, never moves population.
def area_for_pop(pop,m2):
 raw=pop.astype(float)*m2/unit_m2;out=np.floor(raw).astype(np.int32)
 for ci in range(1,173):
  ids=np.flatnonzero((TF==ci)&(pop>0));target=int(round(raw[ids].sum()));diff=target-int(out[ids].sum())
  if diff:
   order=ids[np.lexsort((ids,-(raw[ids]-out[ids])))][:diff];out[order]+=1
 return out
UB=area_for_pop(UF,120);RB=area_for_pop(r.ravel(),250)
assert not np.any((UB+RB)>UNITS) and not np.any((UB+RB)[wf])
left=np.where(validf,UNITS-UB-RB,0).astype(np.int32)
# Protection candidates reserve <=10% of surveyed forest-context area, at most half of any remaining cell.
# Never displace existing candidate population; no actual legal designation.
protect=np.zeros_like(left);restore=np.zeros_like(left)
for ci in range(1,173):
 ids=np.flatnonzero((TF==ci)&fcf&~wf)
 if not len(ids):continue
 # remote/less-populated cells first. Only use available fraction after settlement envelope.
 score=hf[ids]*2+np.minimum(PF[ids]/1200,1)
 order=ids[np.lexsort((ids,score))];target=int(len(ids)*UNITS*.10)
 caps=left[order]//2
 cum=np.cumsum(caps,dtype=np.int64);take=np.minimum(caps,np.maximum(0,target-(cum-caps))).astype(np.int32)
 protect[order]=take;left[order]-=take
 # Restoration candidates require proximity to historical sites/routes and no unverified relocation.
 ids=np.flatnonzero((TF==ci)&fcf&~wf&(hf>=.20)&(protect==0))
 if not len(ids):continue
 score=hf[ids]-np.minimum(PF[ids]/1800,1)*.4
 order=ids[np.lexsort((ids,-score))];target=int(len(ids)*UNITS*.03)
 caps=left[order]//4;cum=np.cumsum(caps,dtype=np.int64);take=np.minimum(caps,np.maximum(0,target-(cum-caps))).astype(np.int32)
 restore[order]=take;left[order]-=take
base_left=left.copy()
def allocation(coef,save_grid=False):
 crop=np.zeros_like(base_left);pasture=np.zeros_like(base_left);conditional=np.zeros_like(base_left)
 profiles=[];left=base_left.copy()
 for ci in range(1,173):
  ids=np.flatnonzero((TF==ci)&(ef|ff)&~wf)
  target=int(round(PF[TF==ci].sum()*coef/unit_m2))
  # Prior nonforest screen favored. Forest-context subset only for conditional post-history land-use review.
  # Current settlement and historic proximity support priority, not actual conversion rights/land productivity.
  score=1.6*hf[ids]+np.log1p(PF[ids])/6+ef[ids]*1.2+(pre[ids]>0)*.25
  # Former forest survey cells not near candidate historical development are left unresolved.
  allow=ef[ids]|(ff[ids]&(hf[ids]>=.12))
  ids=ids[allow];score=score[allow]
  order=ids[np.lexsort((ids,-score))]
  cap=np.minimum(left[order],np.where(ef[order],600,400))
  cum=np.cumsum(cap,dtype=np.int64);q=np.minimum(cap,np.maximum(0,target-(cum-cap))).astype(np.int32)
  past=(pre[order]==6)|((bf[order]&31)==0)
  is_cond=~ef[order]
  crop[order]=np.where(~is_cond&~past,q,0);pasture[order]=np.where(~is_cond&past,q,0);conditional[order]=np.where(is_cond,q,0);left[order]-=q
  total=int(q.sum());profiles.append(dict(country_id=idx[ci],target_units=target,allocated_units=total,unmet_units=target-total,nonforest_crop_units=int(crop[order].sum()),nonforest_pasture_units=int(pasture[order].sum()),forest_history_conditional_units=int(conditional[order].sum()),allocated_cell_count=int(np.count_nonzero(q))))
 if save_grid:
  assert np.all(left>=0) and not np.any((crop+pasture>0)&~ef) and not np.any((conditional>0)&~ff)
  assert not np.any((conditional>0)&(hf<.12)) and np.all(UB+RB+protect+restore+crop+pasture+conditional+left==np.where(validf,UNITS,0))
  return profiles,crop,pasture,conditional,left
 return profiles
cases={'low_500m2':allocation(500),'balanced_1000m2':None,'high_1500m2':allocation(1500)}
bal,CP,PA,CF,RE=allocation(1000,True);cases['balanced_1000m2']=bal
# Fraction arrays in one-thousandth of original cells; natural remainder unknown outside documented layers.
grids={'urban_footprint':UB,'rural_footprint':RB,'nonforest_crop':CP,'nonforest_pasture':PA,'forest_history_conditional':CF,'restoration_candidate':restore,'protection_reservation':protect,'unassigned':RE}
# Preserve all full arrays except remainder, which is exactly derivable from territory and 7 persisted arrays.
for k,v in grids.items():assert v.min()>=0 and v.max()<=1000
np.savez_compressed(D/'land-use-candidate.npz',**{k:v.reshape(H,W).astype(np.uint16) for k,v in grids.items() if k!='unassigned'},history_stage_coarse=stage_c,history_proximity_coarse=np.round(proximity*1000).astype(np.uint16),minashiro_known_water=water_known)
countries=list(csv.DictReader(open(D.parent/src['countries']),delimiter='\t'))
records=[]
for c in countries:
 ci=idx.index(c['id']);ids=np.flatnonzero(TF==ci);z=bal[ci-1]
 assert z['country_id']==c['id']
 areas={k:round(v[ids].sum()*AREA/1000,6) for k,v in grids.items()}
 records.append(dict(country_id=c['id'],country_ja=c['country_ja'],population=int(c['population']),urban_population=int(c['urban_population']),territory_km2=round(len(ids)*AREA,6),areas_km2=areas,known_W87_survey_cells=int(np.count_nonzero((ef|ff)[ids])),W87_forest_survey_cells=int(np.count_nonzero(ff[ids])),planned_farmland_target_km2=round(z['target_units']*AREA/1000,6),farmland_or_conditional_km2=round(z['allocated_units']*AREA/1000,6),unmet_target_km2=round(z['unmet_units']*AREA/1000,6),actual_land_cover_verified=False,actual_land_rights_verified=False,actual_crop_yield_verified=False))
put('country-land-use-candidates.json',records)
put('land-use-sensitivity.json',{'comparison_m2_per_person':[500,1000,1500],'cases':{k:{'target_km2':round(sum(x['target_units'] for x in v)*AREA/1000,6),'allocated_km2':round(sum(x['allocated_units'] for x in v)*AREA/1000,6),'unmet_km2':round(sum(x['unmet_units'] for x in v)*AREA/1000,6),'countries_nonzero':sum(x['allocated_units']>0 for x in v),'countries_target_unmet':sum(x['unmet_units']>0 for x in v)} for k,v in cases.items()},'note':'hypothetical area pressure, not food yield or land ownership'})
summary={'countries':172,'population':int(p.sum()),'urban_population':int(u.sum()),'territory_cells':int(valid.sum()),'cell_area_km2':AREA,'unit_fraction':1000,'areas_km2':{k:round(v.sum()*AREA/1000,6) for k,v in grids.items()},'forest_context_known_subset_cells':int(forest_context.sum()),'forest_history_conditional_cells':int(np.count_nonzero(CF)),'countries_with_conditional_or_nonforest_proposal':sum(x['allocated_units']>0 for x in bal),'countries_without_proposal':sum(x['allocated_units']==0 for x in bal),'countries_with_unmet_area_target':sum(x['unmet_units']>0 for x in bal),'known_water_overlap':int(np.count_nonzero((UB+RB+CP+PA+CF+restore+protect)[wf])),'unresolved_natural_cover_area_km2':round(RE[~fcf].sum()*AREA/1000,6),'unassigned_forest_context_area_km2':round(RE[fcf].sum()*AREA/1000,6),'source_hashes':hashes,'history_nodes':len(nodes),'history_routes_with_exchange_candidates':len(route_dates),'actual_landuse_verified':0,'actual_protected_areas_verified':0,'actual_historical_conversions_verified':0,'missing_source_layers':['full original terrain/resource candidate grid','full original soil/biome/climate/water grid'],'status':'recoverable-source arithmetic design, not actual land cover, land development, historical reconstruction, farming or legal protected designation'}
put('land-use-review.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2))
