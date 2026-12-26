"""WORLD105 supply screening, no production capacity inferred. Reads source files; outputs only candidate diagnostic."""
from pathlib import Path
import csv,json,gzip,hashlib,math,os
from collections import Counter,defaultdict
import numpy as np
P=Path(__file__).resolve().parent
SRC=Path('/tmp/livs-w101-integration/country-source/docs/design')
NATURE=Path('/tmp/livs-w101-nature/docs/design')
GEO=Path('/workspace/scratch/b46886e90ef6/livs-geo-cache/docs/design')
W104=Path('/tmp/livs-w104-population/country-comparison.csv')
IMPACT=Path('/tmp/livs-w104-impact/country-impact.json.gz')
GRID=Path('/tmp/livs-w105-population/population-candidate.npz')
AREA=4*math.pi*1250**2/(1500*3000)
def read(p):return json.load(gzip.open(p) if p.suffix=='.gz' else p.open())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def npsha(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def ratio(a,b):return a/b if b else None
def src(path,key='country_id'):return {r[key]:r for r in read(SRC/path)}
F=src('world-food-r01/country-food-candidates.json')
H=src('world-housing-r01/country-housing-comparison.json')
L=src('world-land-use-r01/country-land-use-candidates.json')
I=src('world-industry-r01/country-industry-review-candidates.json')
U=defaultdict(list)
for r in read(SRC/'world-utilities-r01/utility-zone-candidates.json'):U[r['country_id']].append(r)
counts={r['raw_id']:r for r in csv.DictReader(W104.open(encoding='utf-8-sig'))}
impact={r['country_id']:r['metrics'] for r in read(IMPACT)}
audit=read(Path('/tmp/livs-w104-impact/candidate-audit.json'))
assert sha(W104)==audit['candidate_sha256']=="42f0669ed431ee1bee08d5b728fd317f064f279427e77e16926d3a2ce7449655"
assert len(counts)==len(F)==len(L)==len(H)==len(I)==len(U)==len(impact)==172
assert set(counts)==set(F)==set(L)==set(H)==set(I)==set(U)==set(impact)
# Effective atlas and recovered W65 context flags; W71 local patch overrides only its original rectangle.
atlaspath=GEO/'world-minashiro-r01/effective-atlas-candidate.npz'
patchpath=GEO/'world-minashiro-r01/nature-patch.npz'
atlas=np.load(atlaspath)['territorial_index'];assert npsha(atlas)=="e79ad5c390e138ec36dae0162fe22f441d0f10b8c2632616ff9c2a5d970c9069"
idx=read(SRC/'world-borders-r01/atlas-review.json')['id_grid_index'];assert set(idx[1:])-{'C7-RESERVED','ISLE-UNRESOLVED'}==set(counts)
country_pairs=[(n,c) for n,c in enumerate(idx) if c in counts]
assert atlas.shape==(1500,3000)
rp=NATURE/'world-resources-r01/resources-candidate.npz';res=np.load(rp)
patch=np.load(patchpath);y0,y1,x0,x1=patch['crop'];sl=(slice(y0,y1),slice(x0,x1))
# Current territory membership vs original land mask coverage. Recovered W65 fields are flags only.
origland=res['landmask']
hydro=res['water_overlay'].copy();hydro[sl]=patch['water_overlay']
old_popgrid=np.load(GEO/'world-population-r01/population-grid.npz')['population']
flags={}
for key in ['rainfed','water_limited','irrigation_context','forest_potential','grazing_potential','waterbody_near','drainage_near','coast_near','agricultural_settlement_context','water_overlay']:
    f=res[key].astype(bool)
    if key in patch:f[sl]=patch[key].astype(bool)
    flags[key]=f
valid_flags=origland.copy();valid_flags[sl]=patch['island_mask']
geoflag={k:np.bincount(atlas.ravel(),weights=v.ravel(),minlength=len(idx)) for k,v in flags.items()}
cov=np.bincount(atlas.ravel(),weights=valid_flags.ravel(),minlength=len(idx))
allcells=np.bincount(atlas.ravel(),minlength=len(idx))
# W59 seasonal coarse runoff in mm-cell. Allocate only its original territory-overlapping land cells as W59
# did; no direct transfer of seasonal values to newly formed islands and no conversion to world calendar.
waterp=NATURE/'world-water-network-r01/seasonal-water.npz';W=np.load(waterp)
f=W['land_fraction'];assert f.shape==(300,600)
orig_frac=origland.reshape(300,5,600,5).sum((1,3))/25
assert np.array_equal(f,orig_frac)
seasons=[]
for k in range(4):
    mm=np.divide(W['runoff'][k],f,out=np.zeros_like(f),where=f>0)
    mmfine=np.repeat(np.repeat(mm,5,axis=0),5,axis=1)
    # Original-land seasonal water potential, no watershed ownership or source availability.
    vals=np.bincount(atlas[origland],weights=mmfine[origland]*AREA/1e6,minlength=len(idx))
    expected=W['runoff'][k].sum()*25*AREA/1e6
    assert abs(vals.sum()-expected)<1e-6
    seasons.append(vals)
orig_overlap=np.bincount(atlas.ravel(),weights=origland.ravel(),minlength=len(idx))
# W85 topology and unresolved throughput, not import route volumes.
roads=read(SRC/'world-transport-r01/road-corridors.json');seas=read(SRC/'world-transport-r01/sea-corridors.json');rails=read(SRC/'world-transport-r01/rail-corridor-candidates.json');airs=read(SRC/'world-transport-r01/air-link-candidates.json')
routeinfo={c:defaultdict(set) for c in counts}
for e in roads+seas:
    for a,b in [(e['from_country'],e['to_country']),(e['to_country'],e['from_country'])]:
        if a==b:
            if e['mode']=='road' and len(e.get('crossed_territories', []))>1:routeinfo[a]['domestic_road_via_third_ids'].add(e['id'])
            else:routeinfo[a]['domestic_'+e['mode']+'_ids'].add(e['id'])
        else:
            routeinfo[a]['international_'+e['mode']+'_ids'].add(e['id']);routeinfo[a]['candidate_neighbor_countries'].add(b)
hubc={h['hub_id']:h['country_id'] for h in csv.DictReader((SRC/'world-cities-r01/urban-centers.tsv').open(),delimiter='\t')}
for kind,routes in [('rail',rails),('air',airs)]:
    for e in routes:
        a,b=hubc[e['from_hub']],hubc[e['to_hub']]
        for x,y in [(a,b),(b,a)]:
            routeinfo[x][('domestic_' if x==y else 'international_')+kind+'_ids'].add(e['id'])
# Per-country candidate spatial exposure if exact new W105 grid exists. Keep optional input honest.
popgrid=None;grid_exposure=None
if GRID.exists():
    pp=np.load(GRID);urban=pp['urban_population'];rural=pp['rural_population']
    assert urban.shape==rural.shape==atlas.shape and urban.min()>=0 and rural.min()>=0
    popgrid=(urban.astype(np.int64)+rural.astype(np.int64));nz=np.isin(atlas,[n for n,c in country_pairs])
    assert not np.any(popgrid[~nz])
    bycountry=np.bincount(atlas.ravel(),weights=popgrid.ravel(),minlength=len(idx)).astype(np.int64)
    byurban=np.bincount(atlas.ravel(),weights=urban.ravel(),minlength=len(idx)).astype(np.int64)
    for n,c in country_pairs:
        assert bycountry[n]==int(counts[c]['candidate_population']) and byurban[n]==int(counts[c]['candidate_urban'])
    grid_exposure={k:np.bincount(atlas.ravel(),weights=(popgrid*v).ravel(),minlength=len(idx)).astype(np.int64) for k,v in flags.items() if k!='water_overlay'}
    grid_exposure['known_flag_coverage']=np.bincount(atlas.ravel(),weights=(popgrid*valid_flags).ravel(),minlength=len(idx)).astype(np.int64)
    # Codes 1/2 are original inland water/deep water; codes 3–5 are distinct scenario overlays.
    old_hydro={str(k):np.bincount(atlas.ravel(),weights=(old_popgrid*(hydro==k)).ravel(),minlength=len(idx)).astype(np.int64) for k in range(1,6)}
    new_hydro={str(k):np.bincount(atlas.ravel(),weights=(popgrid*(hydro==k)).ravel(),minlength=len(idx)).astype(np.int64) for k in range(1,6)}
    assert sum(new_hydro[str(k)].sum() for k in (1,2))==0
    assert sum(old_hydro[str(k)].sum() for k in (1,2))==0
    def area_units(p,m2):
        raw=p.ravel().astype(float)*m2/(AREA*1000)
        out=np.floor(raw).astype(np.int32)
        flat=atlas.ravel()
        for ci,c in country_pairs:
            ids=np.flatnonzero((flat==ci)&(p.ravel()>0))
            target=int(round(raw[ids].sum()));diff=target-int(out[ids].sum())
            if diff:
                order=ids[np.lexsort((ids,-(raw[ids]-out[ids])))][:diff];out[order]+=1
        return out.reshape(atlas.shape)
    uf=area_units(urban,120);rf=area_units(rural,250);overflow=uf+rf>1000;wet_overlap=(uf+rf>0)&np.isin(hydro,[1,2])
    assert not np.any(wet_overlap)
    overflow_cells=np.bincount(atlas.ravel(),weights=overflow.ravel(),minlength=len(idx))
    overflow_pop=np.bincount(atlas.ravel(),weights=(popgrid*overflow).ravel(),minlength=len(idx))
    overflow_units=np.bincount(atlas.ravel(),weights=np.maximum(uf+rf-1000,0).ravel(),minlength=len(idx))
    urban_footprint=np.bincount(atlas.ravel(),weights=uf.ravel(),minlength=len(idx))*AREA/1000
    rural_footprint=np.bincount(atlas.ravel(),weights=rf.ravel(),minlength=len(idx))*AREA/1000
    grid_exposure['water_overlay']=np.bincount(atlas.ravel(),weights=(popgrid*flags['water_overlay']).ravel(),minlength=len(idx)).astype(np.int64)
def bounds(m,name):return m[name]['new']
reps='N08 N06 N12 N15 N18 N21 N25 N28 N10 N11 N13 N14 P032 P111 P104 P109 P102 P099'.split()
real={'N08':'日本','N06':'中国','N12':'ノルウェー','N15':'リビア','N18':'コンゴ民主共和国','N21':'米国','N25':'ペルー','N28':'オーストラリア','N10':'ドイツ','N11':'アイルランド','N13':'セルビア','N14':'ウクライナ','P032':'フランス','P111':'英国','P104':'スペイン','P109':'イタリア','P102':'オランダ','P099':'スイス'}
rows=[]
for n,c in country_pairs:
    m=impact[c];q=counts[c];pop=int(q['candidate_population']);assert pop==bounds(m,'population')
    f=F[c];l=L[c];h=H[c];zones=U[c]
    assert allcells[n]==int(q['land_cells'])
    assert sum(z['water_l_14d'] for z in zones)==m['water_l_14d']['old']
    assert sum(z['electricity_Wh_14d'] for z in zones)==m['electricity_Wh_14d']['old']
    assert f['food_meal_envelope_14d']==m['meals_14d']['old']
    assert h['household_need']==m['households']['old']
    ar=l['areas_km2'];nonforest=ar['nonforest_crop']+ar['nonforest_pasture'];conditional=ar['forest_history_conditional'];oldalloc=f['allocated_area_km2']
    # W88's existing comparison design target of 1000m² per person, balanced to 1/1000th cell area.
    target=round(pop*1000/(AREA*1000))*AREA/1000
    oldtarget=round(int(q['baseline_population'])*1000/(AREA*1000))*AREA/1000
    assert abs(oldtarget-l['planned_farmland_target_km2'])<1e-5
    meals=bounds(m,'meals_14d');hold=h['usable_units'];match=h['size_and_affordability_ceiling']
    edges={k:sorted(v) for k,v in routeinfo[c].items()}
    extcount=sum(len(edges.get('international_'+mode+'_ids',[])) for mode in ['road','sea','rail','air'])
    # W87/88 are independent overlapping land scenarios; do not add the two.
    pres=[]
    if target>nonforest:pres.append("W88_nonforest_land_target_gap")
    if oldalloc==0:pres.append("W87_zero_allocated_area_not_zero_actual_production")
    if geoflag['rainfed'][n]/allcells[n]<.05:pres.append("low_rainfed_flag_share_below_5pct")
    if geoflag['waterbody_near'][n]/allcells[n]<.01:pres.append("low_waterbody_context_below_1pct")
    if hold<bounds(m,'households'):pres.append("housing_gap_even_using_frozen_old_usable_units")
    if extcount==0:pres.append("no_external_candidate_edge_recorded_not_isolation")
    if float(q['candidate_population_ratio'])>=2:pres.append("population_ge_2x")
    if grid_exposure and overflow_cells[n]>0:pres.append('W88_settlement_footprint_proxy_exceeds_cell_capacity')
    if grid_exposure and sum(new_hydro[str(k)][n] for k in (3,4,5))>0:pres.append('population_in_shallow_or_unresolved_water_habitat_review_not_surface_water')
    out={'country_id':c,'name_candidate':q['name_ja'],'reference_footprints':json.loads(q['reference_footprints']),'representative_real_label':real.get(c),'representative':c in reps,'status':'diagnostic_candidate_not_adopted','population_old':m['population']['old'],'population_new':pop,'urban_old':m['urban_population']['old'],'urban_new':bounds(m,'urban_population'),'geo':{'cell_area_km2':AREA,'country_cells':int(allcells[n]),'context_covered_cells':int(cov[n]),'original_W59_overlap_cells':int(orig_overlap[n]),'flags_cells':{k:int(v[n]) for k,v in geoflag.items()},'population_exposure':{k:int(v[n]) for k,v in grid_exposure.items()} if grid_exposure else None,'hydrology_overlay_population_old_by_code':{k:int(v[n]) for k,v in old_hydro.items()} if grid_exposure else None,'hydrology_overlay_population_new_by_code':{k:int(v[n]) for k,v in new_hydro.items()} if grid_exposure else None},'water':{'demand_l_14d_old':m['water_l_14d']['old'],'demand_l_14d_new':bounds(m,'water_l_14d'),'wastewater_l_14d_new':bounds(m,'wastewater_l_14d'),'model_season_runoff_potential_km3_original_land_overlap':[float(x[n]) for x in seasons],'world_calendar_conversion':None,'original_zone_water_directions':dict(Counter(z['water_source_direction'] for z in zones)),'water_source_capacity_l_14d':None,'actual_supply_l_14d':None,'actual_gap_l_14d':None,'required_supply_if_no_local_source_l_14d':bounds(m,'water_l_14d')},'food':{'meal_eq_14d_old':m['meals_14d']['old'],'meal_eq_14d_new':meals,'grocery_eq_14d':bounds(m,'grocery'),'diner_eq_14d':bounds(m,'diner'),'W87_eligible_unique_cells':f['unique_eligible_cells'],'W87_allocated_km2':oldalloc,'W87_crop_pasture_candidate_cells':f['allocated_candidate_cells'],'W87_required_meal_eq_per_km2_per_14d_if_frozen_allocation_only':ratio(meals,oldalloc),'W88_nonforest_km2':nonforest,'W88_forest_conditional_km2_separate':conditional,'W88_required_meal_eq_per_km2_per_14d_if_nonforest_only':ratio(meals,nonforest),'W88_required_area_km2_new_1000m2_per_person_scenario':target,'W88_nonforest_area_gap_km2_if_frozen':max(0,target-nonforest),'W88_area_gap_km2_including_conditional_if_frozen':max(0,target-nonforest-conditional),'actual_crop_yield':None,'actual_food_capacity_meal_eq_14d':None,'actual_import_requirement_meal_eq_14d':None,'actual_harvest_mass':None,'required_import_if_zero_local_production_or_inventory_meal_eq_14d':meals,'fishery_context':f['fishery_direction']},'energy':{'electricity_Wh_14d_old':m['electricity_Wh_14d']['old'],'electricity_Wh_14d_new':bounds(m,'electricity_Wh_14d'),'energy_option_counts_in_old_zones':dict(Counter(k for z in zones for k in z['energy_options'])),'actual_power_capacity_Wh_14d':None,'actual_generation_Wh_14d':None,'actual_import_requirement_Wh_14d':None,'required_Wh_14d_if_no_local_generation':bounds(m,'electricity_Wh_14d'),'industrial_prior':I[c]['existing_industry_direction'],'technology_candidate_ids':I[c]['priority_tech_ids']},'land_pressure':{'W88_old_urban_footprint_km2':ar['urban_footprint'],'W88_old_rural_footprint_km2':ar['rural_footprint'],'W88_new_urban_area_scenario_km2':float(urban_footprint[n]) if grid_exposure else None,'W88_new_rural_area_scenario_km2':float(rural_footprint[n]) if grid_exposure else None,'W88_urban_area_delta_km2':float(urban_footprint[n])-ar['urban_footprint'] if grid_exposure else None,'W88_rural_area_delta_km2':float(rural_footprint[n])-ar['rural_footprint'] if grid_exposure else None,'W88_overflow_cells':int(overflow_cells[n]) if grid_exposure else None,'W88_population_on_overflow_cells':int(overflow_pop[n]) if grid_exposure else None,'W88_excess_footprint_km2':float(overflow_units[n])*AREA/1000 if grid_exposure else None,'actual_land_development_verified':False},'housing':{'households_new':bounds(m,'households'),'old_usable_units_candidate':hold,'old_matching_ceiling_candidate':match,'minimum_unmatched_if_frozen_old_usable_units':max(0,bounds(m,'households')-hold),'pressure_if_frozen_old_matching_ceiling':max(0,bounds(m,'households')-match),'actual_capacity':None},'transport':{'candidate_edge_counts':{k:len(v) for k,v in edges.items()},'candidate_edges':edges,'candidate_external_edge_count_road_sea_rail_air':extcount,'throughput_tonnes_14d':None,'actual_trade_capacity':None,'demand_boardings_14d':bounds(m,'transit_14d'),'required_import_mass_tonnes_14d':None,'conditional_food_import_meal_eq_14d_if_no_domestic_output':meals,'verified_actual_operation':False},'review_flags':pres}
    rows.append(out)
(P/'country-supply-screen.json.gz').write_bytes(gzip.compress((json.dumps(rows,ensure_ascii=False,separators=(',',':'))+'\n').encode(),mtime=0))
# Output structured review and independently validate invariants. The value under condition zero
# local supply is a demand requirement, not actually required imports or capacity.
checks=[]
def ck(label,value):
    checks.append({'name':label,'passed':bool(value)})
ck('172 unique countries and exact input set',len(rows)==172 and {r['country_id'] for r in rows}==set(counts))
ck('18 representative IDs exact',sum(r['representative'] for r in rows)==18 and {r['country_id'] for r in rows if r['representative']}==set(reps))
ck('population and urban totals',sum(r['population_new'] for r in rows)==500_000_000 and sum(r['urban_new'] for r in rows)==350_000_000)
ck('all 172 countries W105 geospatial exposure available',grid_exposure is not None)
ck('source W104 exact hash',sha(W104)==audit['candidate_sha256'])
ck('surface water codes 1/2 old/new zero',all(sum(r['geo'][key][str(k)] for k in (1,2))==0 for r in rows for key in ['hydrology_overlay_population_old_by_code','hydrology_overlay_population_new_by_code']))
ck('W88 urban-rural hypothetical cell capacity no overflow',sum(r['land_pressure']['W88_overflow_cells'] for r in rows)==0)
ck('water 14d total unchanged',sum(r['water']['demand_l_14d_new'] for r in rows)==756_000_000_000)
ck('electricity 14d total unchanged',sum(r['energy']['electricity_Wh_14d_new'] for r in rows)==21_350_000_000_000)
ck('food 14d total unchanged',sum(r['food']['meal_eq_14d_new'] for r in rows)==21_000_000_000)
ck('transport 14d demand unchanged',sum(r['transport']['demand_boardings_14d'] for r in rows)==3_950_000_000)
for r in rows:
    cid=r['country_id'];w=r['water'];f=r['food'];h=r['housing'];e=r['energy'];t=r['transport'];g=r['geo'];p=r['population_new'];land=r['land_pressure']
    ck(cid+': supply/transport capacity unknown, no fabricated gap',all(v is None for v in [w['water_source_capacity_l_14d'],w['actual_supply_l_14d'],w['actual_gap_l_14d'],f['actual_food_capacity_meal_eq_14d'],f['actual_import_requirement_meal_eq_14d'],e['actual_generation_Wh_14d'],e['actual_import_requirement_Wh_14d'],t['throughput_tonnes_14d'],t['actual_trade_capacity'],h['actual_capacity']]))
    ck(cid+': conservation and land scenario denominator',f['meal_eq_14d_new']==42*p and f['grocery_eq_14d']+f['diner_eq_14d']==42*p and abs(f['W88_required_area_km2_new_1000m2_per_person_scenario']-p/1000)<=AREA/2000+1e-6)
    ck(cid+': condition zero supply is demand not actual import',f['required_import_if_zero_local_production_or_inventory_meal_eq_14d']==f['meal_eq_14d_new'] and w['required_supply_if_no_local_source_l_14d']==w['demand_l_14d_new'] and e['required_Wh_14d_if_no_local_generation']==e['electricity_Wh_14d_new'])
    ck(cid+': old frozen area division zero explicit null',(f['W87_required_meal_eq_per_km2_per_14d_if_frozen_allocation_only'] is None)==(f['W87_allocated_km2']==0))
    ck(cid+': housing pressure separate actual capacity',h['minimum_unmatched_if_frozen_old_usable_units']==max(0,h['households_new']-h['old_usable_units_candidate']) and land['actual_land_development_verified']==False)
    ck(cid+': overlay counts and geographic context',g['population_exposure']['known_flag_coverage']<=p and sum(g['hydrology_overlay_population_new_by_code'].values())<=p)
report={'scope':'design screening; unknown physical supply and trade flow; no geography/country approval','check_count':len(checks),'passed':sum(x['passed'] for x in checks),'failed':sum(not x['passed'] for x in checks),'source_candidate_sha256':sha(W104),'population_grid_sha256':sha(GRID) if GRID.exists() else None,'country_count':len(rows),'representatives':len(reps),'flags':dict(Counter(k for r in rows for k in r['review_flags'])),'total_context_covered_people':sum(r['geo']['population_exposure']['known_flag_coverage'] for r in rows),'hydrology_old_people_by_code':{str(k):sum(r['geo']['hydrology_overlay_population_old_by_code'][str(k)] for r in rows) for k in range(1,6)},'hydrology_new_people_by_code':{str(k):sum(r['geo']['hydrology_overlay_population_new_by_code'][str(k)] for r in rows) for k in range(1,6)},'total_w88_overflow_cells':sum(r['land_pressure']['W88_overflow_cells'] for r in rows),'world_checksums':{'water_l_14d':sum(r['water']['demand_l_14d_new'] for r in rows),'electricity_Wh_14d':sum(r['energy']['electricity_Wh_14d_new'] for r in rows),'food_meal_eq_14d':sum(r['food']['meal_eq_14d_new'] for r in rows),'transport_boardings_14d':sum(r['transport']['demand_boardings_14d'] for r in rows)},'checks':checks}
assert report['failed']==0
(P/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
def tab(r):
    food,water,energy,housing,land,geo,trans=r['food'],r['water'],r['energy'],r['housing'],r['land_pressure'],r['geo'],r['transport']
    return {'country_id':r['country_id'],'real_model_reference':r['representative_real_label'],'LIVS_name_candidate':r['name_candidate'],'population_old':r['population_old'],'population_new':r['population_new'],'urban_population_new':r['urban_new'],'water_L_14d_old':water['demand_l_14d_old'],'water_L_14d_new':water['demand_l_14d_new'],'W59_original_overlap_model_year_runoff_km3':sum(water['model_season_runoff_potential_km3_original_land_overlap']),'water_limited_candidate_people':geo['population_exposure']['water_limited'],'W65_context_unknown_people':r['population_new']-geo['population_exposure']['known_flag_coverage'],'food_meal_eq_old':food['meal_eq_14d_old'],'food_meal_eq_new':food['meal_eq_14d_new'],'W87_allocated_km2':food['W87_allocated_km2'],'W88_nonforest_km2':food['W88_nonforest_km2'],'W88_forest_conditional_km2':food['W88_forest_conditional_km2_separate'],'W88_comparison_area_target_km2':food['W88_required_area_km2_new_1000m2_per_person_scenario'],'W88_nonforest_area_pressure_gap_km2':food['W88_nonforest_area_gap_km2_if_frozen'],'power_Wh14d_old':energy['electricity_Wh_14d_old'],'power_Wh14d_new':energy['electricity_Wh_14d_new'],'W88_old_urban_footprint_km2':land['W88_old_urban_footprint_km2'],'W88_new_urban_footprint_km2_scenario':land['W88_new_urban_area_scenario_km2'],'W88_urban_delta_km2':land['W88_urban_area_delta_km2'],'W88_old_rural_footprint_km2':land['W88_old_rural_footprint_km2'],'W88_new_rural_footprint_km2_scenario':land['W88_new_rural_area_scenario_km2'],'W88_overflow_cells':land['W88_overflow_cells'],'old_usable_units_candidate':housing['old_usable_units_candidate'],'households_new':housing['households_new'],'housing_min_gap_if_frozen_old_usable_units':housing['minimum_unmatched_if_frozen_old_usable_units'],'international_road_candidate_edges':len(trans['candidate_edges'].get('international_road_ids',[])),'international_sea_candidate_edges':len(trans['candidate_edges'].get('international_sea_ids',[])),'international_rail_candidate_edges':len(trans['candidate_edges'].get('international_rail_ids',[])),'international_air_candidate_edges':len(trans['candidate_edges'].get('international_air_ids',[])),'actual_water_supply':'unknown','actual_food_capacity':'unknown','actual_power_generation':'unknown','actual_trade_throughput':'unknown','review_flags':'|'.join(r['review_flags'])}
data=[tab(r) for r in rows];byid={r['country_id']:r for r in data}
for name,rr in [('country-supply-screen.csv',data),('representative18-supply-screen.csv',[byid[i] for i in reps])]:
    with (P/name).open('w',encoding='utf-8-sig',newline='') as file:
        wr=csv.DictWriter(file,fieldnames=list(rr[0]));wr.writeheader();wr.writerows(rr)
manifest={k:{'file':p.name,'sha256':sha(p)} for k,p in {'candidate':W104,'impact':IMPACT,'population_grid':GRID,'atlas':atlaspath,'local_patch':patchpath,'W65_resources':rp,'W59_water':waterp,'W72_old_pop':GEO/'world-population-r01/population-grid.npz','W87_food':SRC/'world-food-r01/country-food-candidates.json','W88_land':SRC/'world-land-use-r01/country-land-use-candidates.json','W93_housing':SRC/'world-housing-r01/country-housing-comparison.json','W90_industry':SRC/'world-industry-r01/country-industry-review-candidates.json','W86_utilities':SRC/'world-utilities-r01/utility-zone-candidates.json','W85_road':SRC/'world-transport-r01/road-corridors.json','W85_sea':SRC/'world-transport-r01/sea-corridors.json','W85_rail':SRC/'world-transport-r01/rail-corridor-candidates.json','W85_air':SRC/'world-transport-r01/air-link-candidates.json'}.items()}
(P/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
# User-readable benchmark country -> fictional name, preserve design-state labels.
out=['# 代表18国：供給成立の比較（候補のみ）','現実地理参照 → LIVS仮名称。水・食料・電力は14世界日の**需要**であって供給能力ではない。W88用地比較1000m²/人は仮定、農業の実必要面積ではない。都市面積120m²/人はW88比較。外部交通接続は候補エッジ数（同じ道路と鉄道は別モード、許可・輸送能力未確認）。','|現実モデル → LIVS|新人口|水需要 L/14日|食事相当/14日|電力 Wh/14日|W88非森林比較面積不足 km²|旧→新 都市比較面積 km²|外部接続 道路/海/鉄道/空|','|---|---:|---:|---:|---:|---:|---:|---|']
for i in reps:
    r=byid[i]
    out.append(f'|{r["real_model_reference"]} → {r["LIVS_name_candidate"]} ({i})|{r["population_new"]:,}|{r["water_L_14d_new"]:,}|{r["food_meal_eq_new"]:,}|{r["power_Wh14d_new"]:,}|{r["W88_nonforest_area_pressure_gap_km2"]:.1f}|{r["W88_old_urban_footprint_km2"]:.1f} → {r["W88_new_urban_footprint_km2_scenario"]:.1f}|{r["international_road_candidate_edges"]}/{r["international_sea_candidate_edges"]}/{r["international_rail_candidate_edges"]}/{r["international_air_candidate_edges"]}|')
out+=['\n食料についてW87作付ゼロとされた国も農業生産ゼロと断定しない。W88森林条件付き面積を非森林と別列で管理し、保全・権利・開発未確認。モデル季節のW59流出量と14世界日の水需要は時間尺度が未対応なので割り算しない。実水源量、収穫、発電、物流容量・輸入必要量、住宅実戸数は全件未確認。']
(P/'representative18-review.md').write_text('\n'.join(out)+'\n')
print({k:v for k,v in report.items() if k!='checks'})
