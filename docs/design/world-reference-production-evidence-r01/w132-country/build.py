"""W132 conditional design-only land/food/access sensitivity. No actual capacity inferred."""
from pathlib import Path
import csv,gzip,io,json,hashlib,subprocess,math
import numpy as np
from scipy.ndimage import label
P=Path(__file__).resolve().parent;R=P.parent;G=R/'livs-geo-cache'; B='cdf73059c0fbf1bc4726bc79205ace9c0397a695'
src=[]
def verify(local,repo):
 p=R/local; blob=hashlib.sha1(b'blob '+str(p.stat().st_size).encode()+b'\0'+p.read_bytes()).hexdigest()
 expect=subprocess.check_output(['git','-C',str(G),'rev-parse',B+':'+repo],text=True).strip()
 assert blob==expect,(local,blob,expect)
 src.append(dict(local=local,repo=repo,git_blob=expect,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 return p
def w131(f):return verify('w131-country/'+f,'docs/design/world-district-country-conditions-r01/w131-country/'+f)
def read(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
countries=read(w131('country-177-conditions.csv'))
prev=read(w131('new-five-footprint-sensitivity.csv'))
clim_summary=read(w131('new-five-climate-access.csv'))
with gzip.open(w131('new-five-cell-allocation.csv.gz'),'rt') as f: cells=list(csv.DictReader(f))
raw=verify('w121-recovered/ecology-source/territorial-allocation-candidate.npz','docs/design/world-177-natural-review-r01/ledger/territorial-allocation-candidate.npz')
cl=verify('w131-country/source/climate.npz','docs/design/world-177-natural-review-r01/climate/climate-ecology-sensitivity.npz')
water=verify('w131-country/source/water.json','docs/design/world-177-natural-review-r01/hydro/five-country-water-review.json')
old=read(verify('w130-country/country-177.csv','docs/design/world-production-inputs-r01/w130-country/country-177.csv'))
oldmap={r['country_id']:r for r in old}
raster=np.load(raw)['territorial_index_candidate'];H,W=raster.shape;A=4*np.pi*1250000**2/(H*W)
cl=np.load(cl); ci={int(y)*W+int(x):i for i,(y,x) in enumerate(zip(cl['rows'],cl['cols']))}
hydro=json.load(open(water))['records']; rm={'P143':'OMN','P144':'ARE','P145':'KWT','P146':'QAT','P147':'PSX'}
checks=[]
def ck(name,cond):
 assert bool(cond),name
 checks.append(name)
def allocate(total,score,cap):
 cap=np.asarray(cap,dtype='i8');weight=np.asarray(score,dtype='f8')
 if total<0 or np.any(cap<0) or np.any(weight<0):raise ValueError('negative')
 out=np.zeros(len(cap),dtype='i8'); target=min(int(total),int(cap[weight>0].sum()))
 while out.sum()<target:
  active=(out<cap)&(weight>0); w=np.where(active,weight,0); remain=target-int(out.sum());ideal=remain*w/w.sum()
  out+=np.minimum(np.floor(ideal).astype('i8'),cap-out)
  rem=target-int(out.sum()); ix=np.lexsort((np.arange(len(cap)),-(ideal-np.floor(ideal)))); ix=ix[(out[ix]<cap[ix])&(w[ix]>0)][:rem];out[ix]+=1
 return out
def validate_policy(s):
 if abs(sum(s['fractions'])-1)>1e-9 or any(x<0 for x in s['fractions']) or min(s['urban_m2'],s['rural_m2'])<=0:raise ValueError('overlapping land policy')
# Four explicit scenarios independent of actual capacities. 
scenarios=[
 dict(id='BASE',label='標準面積・全量自給比較',fractions=[.10,.50,.10,.30],urban_m2=120,rural_m2=250,import_max=0,root_threshold=.5),
 dict(id='COMPACT',label='住宅高密度比較・全量自給',fractions=[.10,.50,.10,.30],urban_m2=60,rural_m2=180,import_max=0,root_threshold=.5),
 dict(id='TRADE',label='住宅高密度・最大70%外部食料',fractions=[.10,.50,.10,.30],urban_m2=60,rural_m2=180,import_max=.7,root_threshold=.5),
 dict(id='DRY',label='乾燥感度・最大70%外部食料',fractions=[.10,.50,.10,.30],urban_m2=60,rural_m2=180,import_max=.7,root_threshold=.75),
 dict(id='LAND',label='居住域15%・最大70%外部食料',fractions=[.15,.45,.10,.30],urban_m2=120,rural_m2=250,import_max=.7,root_threshold=.5)]
for s in scenarios:validate_policy(s)
summ=[];cellout=[];compout=[]; hydroout=[]; allout=[]
ck('177 IDs unique',len(countries)==177==len({r['country_id'] for r in countries}))
ck('697 detached excluded',np.sum(raster>179)==697)
ck('4043 new cells unique',len(cells)==4043==len({r['cell_id'] for r in cells}))
ck('all cells exact raster',(all(raster[int(r['row']),int(r['col'])]==int(r['stable_grid_index']) for r in cells)))
for c in countries:
 cid=c['country_id']; u=int(c['migration_candidate_urban']);r=int(c['migration_candidate_rural']); n=u+r
 ck(cid+' old reference population',u==int(oldmap[cid]['migration_candidate_urban']) and r==int(oldmap[cid]['migration_candidate_rural']))
 ck(cid+' land count',(raster==int(c['stable_grid_index'])).sum()==int(c['total_design_land_cells']))
 demand=120*u+80*r
 ck(cid+' demand matches W131',demand*14==int(c['water_L_14d']))
 # gross capacities required at hypothetical loss factors; not achieved supply.
 allout.append(dict(country_id=cid,stable_grid_index=c['stable_grid_index'],livs_name=c['livs_name'],real_model=c['real_model'],
 W101_old_candidate=c['W101_old_candidate'],W105_legacy_population=c['W105_legacy_population'],migration_candidate_total=n,migration_candidate_urban=u,migration_candidate_rural=r,
 W131_design_land_km2=c['design_land_km2'],W131_eligible6_km2=c['screened_land_km2'],W131_hubs=c['W130_candidate_hubs'],
 water_net_required_L_day=demand,water_gross_required_L_day_loss10=math.ceil(demand/.9),water_gross_required_L_day_loss25=math.ceil(demand/.75),
 water_net_required_L_14d=c['water_L_14d'],power_required_Wh_14d=c['power_Wh_14d'],meals_required_14d=c['meals_14d'],rides_required_14d=c['rides_14d'],
 actual_population='',actual_water_capacity='',actual_food_capacity='',actual_power_capacity='',actual_road_capacity='',natural25_input='',status='candidate demand only; no actual capacity'))
 if cid not in rm:continue
 rows=[x for x in cells if x['country_id']==cid]; yy=np.array([int(x['row']) for x in rows]); xx=np.array([int(x['col']) for x in rows]); elig=np.array([bool(int(x['eligible6'])) for x in rows]); coast=np.array([bool(int(x['coast_proxy'])) for x in rows]);score=np.array([float(x['score']) for x in rows])
 ix=np.array([ci[int(x['cell_id'])] for x in rows]); warm=cl['warm_supported'][ix]; root=cl['soil_case_water_satisfaction'][0,ix]; rain=cl['frozen_W58_precip_mm'][:,ix]
 mask=np.zeros(raster.shape,bool);mask[yy[elig],xx[elig]]=True; lab,nc=label(mask); lids=lab[yy,xx]; coastal=set(lids[elig&coast]); coastal.discard(0)
 ck(cid+' components consistent',nc==int(next(x for x in clim_summary if x['country_id']==cid)['Hstrict_screen6_components']))
 wd=hydro[rm[cid]]
 ck(cid+' old catchment land count',wd['land_cells']==len(rows))
 ck(cid+' old hydrology capacity null',wd['physical_available_runoff'] is None and wd['physical_water_supply'] is None)
 hydroout.append(dict(country_id=cid,reference_code=rm[cid],W108_old_pending_numeric_code=wd['code'],W108_current_grid_code=c['stable_grid_index'],old_outlets=wd['distinct_sea_terminal_outlets'],old_outlets_outside_country=wd['sea_outlet_outside_region_count'],old_crossborder_import_edges=wd['topology_edges_import_from_other_territories'],old_crossborder_export_edges=wd['topology_edges_export_to_other_territories'],old_outlet_associated_catchment_cells=wd['total_matching_outlet_catchment_cells_world'],old_outlet_associated_outside_cells=wd['matching_outlet_catchment_cells_outside_own_area'],net_water_required_m3_day=demand/1000,actual_runoff='',actual_supply='',actual_water_rights='',status='W108 old candidate topology only; no water delivery or hydrological recoupling'))
 for s in scenarios:
  h,f,k,p=s['fractions']; hp=np.where(elig,np.floor(A*h),0).astype('i8'); fp=np.where(elig,np.floor(A*f),0).astype('i8')
  ip=np.where(elig,np.floor(A*k),0).astype('i8'); pp=np.where(elig,np.floor(A*p),math.floor(A)).astype('i8')
  # round-down remainder remains reserve; protected all unsuitable coarse cells.
  ava=warm&np.isfinite(root)&(root>=s['root_threshold'])&elig
  # W131 urban first retained; rounding scores from W131. 
  au=allocate(u,score**2,hp//s['urban_m2']); ar=allocate(r,score,(hp-au*s['urban_m2'])//s['rural_m2'])
  # 1000 m2 original food proxy; allocate farm footprint up to full nominal demand; no yield.
  farm=allocate(n, np.where(ava,np.maximum(root,0),0),np.where(ava,fp//1000,0))
  placed=au+ar; food_eq=int(farm.sum()); imports_needed=n-food_eq
  import_limit=math.floor(n*s['import_max']); import_assistance=min(import_limit,imports_needed); food_gap=imports_needed-import_assistance
  ck(cid+s['id']+' area no category overlap',np.all(hp+fp+ip+pp<=A+1e-5))
  ck(cid+s['id']+' footprint within housing',np.all(au*s['urban_m2']+ar*s['rural_m2']<=hp))
  ck(cid+s['id']+' farm within land',np.all(1000*farm<=fp)&np.all(farm[~ava]==0))
  ck(cid+s['id']+' retained budgets',int(au.sum())<=u and int(ar.sum())<=r and food_eq+import_assistance+food_gap==n)
  # food deficit in proxy equivalents cannot prove meals. Transport bottleneck measured as count by component.
  noncoast=int(placed[~np.isin(lids,list(coastal))].sum())
  offcomp=[i for i in range(1,nc+1) if i not in coastal]
  for i in range(1,nc+1):
   m=lids==i;compout.append(dict(country_id=cid,scenario=s['id'],component=i,eligible_cells=int(m.sum()),has_coast_proxy=int(i in coastal),allocated_population=int(placed[m].sum()),food_equivalent_proxy=int(farm[m].sum()),actual_link_capacity='',actual_port_capacity=''))
  for j,x in enumerate(rows):
   cellout.append(dict(country_id=cid,scenario=s['id'],cell_id=x['cell_id'],stable_grid_index=x['stable_grid_index'],eligible6=int(elig[j]),climate_warm_supported=int(warm[j]),W108_hyp_root_satisfaction=round(float(root[j]),6) if np.isfinite(root[j]) else '',food_screen=int(ava[j]),component=int(lids[j]),coastal_component=int(lids[j] in coastal),housing_m2=int(hp[j]),food_m2=int(fp[j]),industrial_resource_m2=int(ip[j]),protected_m2=int(pp[j]),unallocated_sliver_m2=round(float(A-hp[j]-fp[j]-ip[j]-pp[j]),4),urban_placed=int(au[j]),rural_placed=int(ar[j]),nominal_food_equivalent=int(farm[j])))
  summ.append(dict(country_id=cid,livs_name=c['livs_name'],real_model=c['real_model'],scenario=s['id'],population_candidate=n,urban_candidate=u,rural_candidate=r,urban_placed=int(au.sum()),rural_placed=int(ar.sum()),housing_shortfall=n-int(placed.sum()),food_supported_cells=int(ava.sum()),food_nominal_equiv=food_eq,external_food_proxy_required=imports_needed,external_food_proxy_assumed_max=import_limit,external_food_proxy_assumed_used=import_assistance,remaining_nominal_food_gap=food_gap,external_meals_per_day_proxy=3*imports_needed,noncoastal_placed_population=noncoast,eligible_components=nc,noncoast_components=len(offcomp),net_water_required_m3_day=demand/1000,gross_water_required_m3_day_loss25=math.ceil(demand/.75)/1000,water_hypothetical80pct_shortfall_m3_day=round(demand*.2/1000,3),actual_network_capacity='',actual_food_yield='',actual_water_capacity='',conditional_nominal_land_and_food_fit=int(n==placed.sum() and food_gap==0),formal_adopted=False))
for row in summ:
 if row['scenario']=='BASE':
  prior=next(x for x in prev if x['country_id']==row['country_id'] and float(x['available_fraction'])==.1)
  ck(row['country_id']+' BASE W131 exact deficit',row['housing_shortfall']==int(prior['unallocated_urban'])+int(prior['unallocated_rural']))
  ck(row['country_id']+' BASE urban rural W131',row['urban_placed']==int(prior['allocated_urban']) and row['rural_placed']==int(prior['allocated_rural']))
ck('zero food screen refuses allocation',allocate(15,[0],[100]).sum()==0)
ck('bounded refusal',allocate(20,[1],[10]).sum()==10)
ck('detached codes not assigned',all(int(r['stable_grid_index']) in range(175,180) for r in cellout))
ck('global population conservation',sum(x['migration_candidate_total'] for x in allout)==500000000)
ck('global urban conservation',sum(x['migration_candidate_urban'] for x in allout)==350000000)
ck('global rural conservation',sum(x['migration_candidate_rural'] for x in allout)==150000000)
ck('actual capacity blank all177',all(x['actual_water_capacity']==x['actual_population']==x['actual_food_capacity']==x['actual_power_capacity']==x['actual_road_capacity']=='' for x in allout))
ck('new five total unchanged',sum(x['migration_candidate_total'] for x in allout if x['country_id'] in rm)==1362179)
for a,b in [(dict(fractions=[.15,.5,.1,.3],urban_m2=120,rural_m2=250),'overreserved'),(dict(fractions=[-.1,.7,.1,.3],urban_m2=120,rural_m2=250),'negative')]:
 try:validate_policy(a)
 except ValueError:checks.append('reject '+b)
 else:raise AssertionError(b)
def write(name,rows,compress=False):
 s=io.StringIO();w=csv.DictWriter(s,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows); data=s.getvalue().encode();(P/name).write_bytes(gzip.compress(data,mtime=0) if compress else data)
write('country-177-water-demand-and-conditions.csv',allout)
write('new-five-policy-comparison.csv',summ)
write('new-five-cell-policy.csv.gz',cellout,True)
write('new-five-component-policy.csv',compout)
write('water-catchment-boundary.csv',hydroout)
(P/'source-manifest.json').write_text(json.dumps(dict(base=B,sources=src),ensure_ascii=False,indent=2))
(P/'policy-inputs.json').write_text(json.dumps(dict(status='hypothetical design screen',scenarios=scenarios,land_fraction_order=['housing','food','industrial_resource','protected'],food_area_coefficient_m2_per_person=1000,water_comparison_coef_L_per_day={'urban':120,'rural':80},water_loss_assumptions=[.10,.25],physical_food_yield=None,actual_capacity=None),ensure_ascii=False,indent=2))
(P/'validation.json').write_text(json.dumps(dict(pass_count=len(checks),checks=checks,cell_rows=len(cellout),actual_adoption=False),ensure_ascii=False,indent=2))
print('PASS',len(checks))
for x in summ:print(x['country_id'],x['scenario'],x['housing_shortfall'],x['remaining_nominal_food_gap'],x['noncoastal_placed_population'],x['food_supported_cells'])
