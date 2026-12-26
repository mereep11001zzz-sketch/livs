#!/usr/bin/env python3
"""WORLD65: multiple natural resource potentials and settlement contexts, not settlement or production forecasts."""
from pathlib import Path
P=Path(__file__).resolve().parent
# Same fixed weather, relief, native land grid and seasonal demand as WORLD62/64.
src=P.parent/'world-biomes-r01/build-biomes.py'
exec(compile(src.read_text().split('actual,dry,sat,err=soil(capnp)')[0],str(src),'exec'))
sd=np.load(D/'world-soil-r01/soil-candidate.npz');ice=np.load(D/'world-c7-ice-r01/c7-ice-candidate.npz')
assert np.array_equal(sd['landmask'], L)
hsh=lambda v:hashlib.sha256(v.tobytes()).hexdigest()
assert hsh(sd['capacity_mm'])==json.load(open(D/'world-soil-r01/soil-review.json'))['candidate_hashes']['capacity']
cap=sd['capacity_mm'].ravel()[ids];depth=sd['root_depth_m'].ravel()[ids];bio=sd['vegetation_potential'].ravel()[ids]
sl=slope.ravel()[ids];latv=lat[iy];lonv=lon[ix]
def full(v,dt=np.uint8):
    u=np.zeros(L.size,dt);u[ids]=v;return u.reshape(L.shape)
def near(mask,n=3):
    return ndimage.maximum_filter(mask.astype(np.uint8),size=2*n+1,mode=('nearest','wrap')).astype(bool)
# Land usability: core of previously robust lakes and original inland waters treated as water context.
# Do not assume seasonal and unresolved storage footprint is a persistent water surface.
hyd=sd['water_overlay'];surface_water=(hyd==1)|(hyd==2);ice_mask=ice['grounded_thickness_m']>0
land_eligible=L&~(hyd==2)&~ice_mask
usable=land_eligible.ravel()[ids]
polar=ice['c7_mask'].ravel()[ids]  # no assumed root substrate or usable bed-rock drainage on C7
seasonal_inundation=(hyd==3)|(hyd==4)|(hyd==5)
risk=seasonal_inundation.ravel()[ids]
actual,dry,_,resid=soil(cap)
# General temperate/warm crop proxy; a second cold-season crop would need its own species requirements.
# Moisture ratio is WORLD62 generic growing-water proxy, NOT crop-specific yield.
thermal=(warm>=15)&(grow.sum(0)>=2)
terrain=(sl<=.035)&(depth>=.45)&usable&~risk&~polar
rainfed=terrain&thermal&(actual>=.75)&(dry<=1)
needs_water=terrain&thermal&~rainfed
# Water proximity, not extractable water or hydraulic reach: original water, robust modeled lake core,
# and independent D8 drainage corridors. Distinguish these layers, don't claim continuous discharge.
river=(w['accum_cells']*A>=1000)&L
water_near=near(surface_water,3).ravel()[ids]
river_near=near(river,3).ravel()[ids]&~polar
coast_near=near(O,3).ravel()[ids]
irrigation_context=needs_water&(water_near|river_near)
# Keep forest and grazing opportunity separate; mosaic classes aren't assured forest cover.
forest=usable&~risk&~polar&(np.isin(bio,[1,4,5,9])|(np.isin(bio,[2,3,6])&(actual>=.80)&(depth>=.5)))&(depth>=.3)&(sl<.18)
grazing=usable&~risk&~polar&np.isin(bio,[2,3,6,7])&(warm>=10)&(sl<.10)&(actual>=.45)
# Broad geological prospect belts from mapped structural zones only. No ore grades, tonnes, discoveries.
zones=json.load(open(D/'world-geography-structure-r01/zones.json'))['features']
def distance(points):
    v=np.full(len(ids),np.inf,np.float32)
    for a,b in zip(points[:-1],points[1:]):
        cx=np.cos(np.radians((a[1]+b[1])/2));x=((lonv-a[0]+180)%360-180)*cx;y=latv-a[1]
        bx=((b[0]-a[0]+180)%360-180)*cx;by=b[1]-a[1]
        t=np.clip((x*bx+y*by)/(bx*bx+by*by),0,1)
        v=np.minimum(v,np.hypot(x-bx*t,y-by*t)*np.pi*R/180)
    return v
dm={f['id']:distance(f['points']) for f in zones if f['id']!='G11'}
# prospect categories overlap, encoded as independent bits
arc=(np.minimum(dm['G02'],dm['G07'])<65)&usable
orogen=(np.minimum(dm['G01'],dm['G05'])<65)&usable
old=(np.minimum.reduce([dm[k] for k in ['G03','G06','G08','G09']])<65)&usable
rift=(dm['G04']<60)&usable
prospect=arc.astype(np.uint8)+2*orogen+4*old+8*rift
# Distinct settlement drivers. More than one valid at the same cell.
# Water/terrain screens are necessary site indicators, not enough for safety or habitability.
town_terrain=usable&~risk&~polar&(sl<.045)&(warm>=10)
farm_context=town_terrain&rainfed&(water_near|river_near)
coast_context=town_terrain&coast_near
river_context=town_terrain&river_near
resource_context=town_terrain&(prospect>0)&(river_near|water_near)&~rainfed
drivers=farm_context.astype(np.uint8)+2*coast_context+4*river_context+8*resource_context
# Report mainland component geography. 42 E is a reporting split between C1/C2, not a border.
cc,num=ndimage.label(L,np.array([[0,1,0],[1,1,1],[0,1,0]]))
geo=[('C1',87,45.29),('C2',20.52,51.26),('C3',7.8,6.51),('C4',-100.44,46.05),('C5',-56.64,-10.99),('C6',88.32,-28.51),('C7',-6,-85.81)]
phi=np.radians(latv);lam=np.radians(lonv);ccv=cc.ravel()[ids]
def dist(x,y):
    a,b=np.radians([x,y]);return 2*R*np.arcsin(np.sqrt(np.clip(np.sin((phi-b)/2)**2+np.cos(phi)*np.cos(b)*np.sin((lam-a)/2)**2,0,1)))
main=np.zeros(len(ids),np.uint8)
for i,(key,x,y) in enumerate(geo,1):
    k=ccv[np.argmin(dist(x,y))]
    mask=ccv==k
    if key=='C1':mask&=lonv>=42
    if key=='C2':mask&=lonv<42
    assert np.all(main[mask]==0)
    main[mask]=i
fields={'rainfed':rainfed,'water_limited':needs_water,'irrigation_context':irrigation_context,'forest_potential':forest,'grazing_potential':grazing,'waterbody_near':water_near&usable,'drainage_near':river_near&usable,'coast_near':coast_near&usable,'geologic_prospect':prospect>0,'agricultural_settlement_context':farm_context,'coastal_settlement_context':coast_context,'river_settlement_context':river_context,'resource_settlement_context':resource_context}
def area(mask):
    return float(mask.sum()*A)
region_rows=[]
for i,(key,_,__) in enumerate(geo,1):
    mask=main==i
    region_rows.append(dict(id=key,land_area_km2=area(mask),candidate_area_km2={k:area(v&mask) for k,v in fields.items()}))
mask=main==0
region_rows.append(dict(id='islands_other',land_area_km2=area(mask),candidate_area_km2={k:area(v&mask) for k,v in fields.items()}))
# Representative locations: choose a context within dense local patches, separation; NOT actual city coordinates.
# Aggregate local support in a 9x9 native-cell window (varies physical shape); choose real cells with co-located drivers.
sites=[];kinds=[('F','農業・水辺',farm_context),('P','海岸交流',coast_context),('R','地質資源・水辺',resource_context)]
for suffix,label,field in kinds:
    support=ndimage.uniform_filter(full(field,np.float32),size=9,mode=('nearest','wrap')).ravel()[ids]
    for i,(key,_,__) in enumerate(geo[:6],1):
        sel=(main==i)&field
        for oldsite in sites:
            if oldsite['continent']==key:sel&=dist(*oldsite['lon_lat'])>=50
        if not sel.any():continue
        # Prefer broad contiguous suitable area, tie-break by lower local slope, then cell index.
        candidate=np.flatnonzero(sel)
        order=np.lexsort((ids[candidate],sl[candidate],-support[candidate]))
        j=candidate[order[0]]
        sites.append(dict(id=key+'-'+suffix,continent=key,kind=label,lon_lat=[float(lonv[j]),float(latv[j])],cell_id=int(ids[j]),height_m=float(hv[j]),slope=float(sl[j]),land_use_flags=[k for k,v in fields.items() if v[j]],prospect_bits=int(prospect[j]),moisture_satisfaction=float(actual[j]),water_source_verified=False,site_selected_by='9x9 local context share; broad example only'))
# Japanese-motif island reference centered near 131.4E 34.5N, separate from continental sample.
sel=(main==0)&coast_context&(dist(131.4,34.5181)<120)
if sel.any():
    j=np.flatnonzero(sel)[np.argmin(dist(131.4,34.5181)[sel])]
    sites.append(dict(id='IS-East-P',continent='islands_other',kind='東方島国・海岸交流',lon_lat=[float(lonv[j]),float(latv[j])],cell_id=int(ids[j]),height_m=float(hv[j]),slope=float(sl[j]),land_use_flags=[k for k,v in fields.items() if v[j]],prospect_bits=int(prospect[j]),moisture_satisfaction=float(actual[j]),water_source_verified=False,site_selected_by='closest physical coastal candidate to motif reference'))
# Reuse WORLD61, don't reroute or add catchment runoff twice.
lake=json.load(open(D/'world-lake-balance-r01/lake-balance-review.json'))
runs=lake['runs'];ref=next(x for x in runs if x['scenario']=='reference' and x['initial']=='dry')
fixtures=[]
for upstream,downstream in [('preserved-43','preserved-22'),('preserved-40','preserved-23')]:
    assert lake['upstream_connections'][upstream]==downstream
    rr=[]
    for r in runs:
        u=r['results'][upstream]['seasonal'];v=r['results'][downstream]['seasonal']
        err=max(abs(a['overflow']-b['upstream']) for a,b in zip(u,v))
        assert err<1e-8
        rr.append(dict(scenario=r['scenario'],initial=r['initial'],transfer_km3=sum(a['overflow'] for a in u),receiver_own_external_km3=sum(b['external'] for b in v),receiver_overflow_km3=sum(b['overflow'] for b in v),max_mismatch=err))
    fixtures.append(dict(upstream=upstream,downstream=downstream,cases=rr))
lake_rows=[]
for k in ['G04-L01','G04-L02']:
    v=ref['results'][k];lake_rows.append(dict(id=k,min_depth_m=v['min_depth_m'],ref_depth_end_m=[x['stage_end_m']-(v['max_stage_m']-v['max_depth_m']) for x in v['seasonal']],reference_spill_km3=[x['overflow'] for x in v['seasonal']],all_runs_spill=[[x['overflow'] for x in r['results'][k]['seasonal']] for r in runs]))
assert all(x[1]==0 and x[2]==0 for x in lake_rows[1]['all_runs_spill'])
assert all(x['transfer_km3']==0 for x in fixtures[0]['cases'])
assert sum(x['transfer_km3']>0 for x in fixtures[1]['cases'])==1
assert not np.any(rainfed&needs_water) and not np.any(irrigation_context&~needs_water)
assert all(np.all(~v|usable) for k,v in fields.items())
assert np.all(drivers[~usable]==0) and np.all(drivers[polar]==0)
assert not np.any(forest&polar) and not np.any(rainfed&polar) and not np.any(river_near&polar)
out=dict(landmask=L,oceanmask=O,water_overlay=hyd,terrain_eligible=full(usable),mainland_reporting=full(main),prospect_bits=full(prospect),settlement_drivers=full(drivers),seasonal_water_risk=full(risk))
out.update({k:full(v) for k,v in fields.items()})
np.savez_compressed(P/'resources-candidate.npz',**out)
report=dict(status='design screens for different land uses, not land ownership, actual production, safe supply, or city placement',source_hashes={'land':hsh(L),'ocean':hsh(O),'height':hsh(h),'soil_capacity':hsh(sd['capacity_mm']),'vegetation':hsh(sd['vegetation_potential']),'water_overlay':hsh(hyd)},candidate_area_km2={k:area(v) for k,v in fields.items()},regions=region_rows,representative_sites=sites,water_fixtures=fixtures,lake_seasonality=lake_rows,water_residual_mm=resid,prospect_legend={'1':'島弧・弧状山地：火成活動関連の調査候補','2':'衝突・造山帯：構造と変成関連の調査候補','4':'古い高地：基盤岩と鉱化履歴の調査候補','8':'リフト帯：断裂・熱水・盆地関連の調査候補'},no_assumed_ore=True,no_confirmed_supply=True)
(P/'resource-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('global km2',report['candidate_area_km2']);print('sites',[(x['id'],x['lon_lat']) for x in sites]);print('lake',lake_rows);print('fixtures',fixtures)
