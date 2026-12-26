#!/usr/bin/env python3
"""WORLD60: compare all-carve with storage-aware local river profiles; two rift basin trials.
This changes a copy of the coarse height grid only, not final terrain, actual water, or original R04.
"""
import json,hashlib
from pathlib import Path
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent;D=P.parent
Z=np.load(D/'world-elevation-r01/elevation-candidate.npz');WAT=np.load(D/'world-watersheds-r01/watershed-candidate.npz')
review=json.load(open(D/'world-water-network-r01/water-network-review.json'));wr=json.load(open(D/'world-watersheds-r01/watershed-review.json'))
raw=Z['height_m'];land=Z['landmask'];sea=Z['oceanmask'];H,W=raw.shape;N=H*W;area=review['area_per_cell_km2'];R=1250.
assert hashlib.sha256(raw.tobytes()).hexdigest()==wr['elevation_grid_sha256']
base=raw.ravel().astype(np.int32);fill=WAT['diagnostic_spill_m'].ravel()
def wrap_labels(mask):
    lab,n=ndimage.label(mask);parent=np.arange(n+1,dtype=np.int32)
    def root(x):
        while x!=parent[x]:x=parent[x]
        return x
    for a,b in zip(lab[:,0],lab[:,-1]):
        if a and b:parent[root(a)]=root(b)
    return np.array([root(i) for i in range(n+1)],np.int32)[lab]
dep=wrap_labels((WAT['diagnostic_spill_m']>raw)&land).ravel()
counts=np.bincount(dep);large=(dep>0)&(counts[dep]*area>=1000)
# All candidate storage components used by the retained main paths must have one constant spill.
assert all(len(np.unique(fill[dep==k]))==1 for k in np.unique(dep[large]))
routes=review['channels']+[v['main_inlet'] for v in review['inland_water'] if 'main_inlet' in v]
routes=[x for x in routes if x['continent_group']!='C7'] # polar bedrock is not liquid river
cuts=np.zeros(N,np.int32);allcut=np.zeros(N,np.int32);pinned=np.zeros(N,bool)
rows=[];protected_ids=set();profile_up=0
for route in routes:
    p=np.asarray(route['mainstem_cell_ids']);h=base[p];mask=large[p];before=int(np.count_nonzero(np.diff(h)>0))
    # Counterfactual: carve-grade all the way through each storage area.
    cut=np.minimum.accumulate(h);allcut[p]=np.maximum(allcut[p],h-cut)
    # Preserve large depression bed, use diagnostic spill plane as conditional maximum stage.
    eff=np.where(mask,fill[p],h);graded=np.minimum.accumulate(eff)
    assert np.array_equal(graded[mask],fill[p[mask]])
    ground=np.where(mask,h,graded);assert np.all(ground<=h);assert np.all(ground>0)
    cuts[p]=np.maximum(cuts[p],h-ground);pinned[p]=True
    after=int(np.count_nonzero(np.diff(graded)>0));assert after==0
    profile_up+=after;protected_ids.update(int(k) for k in np.unique(dep[p[mask]]))
    rows.append({'id':route.get('id',f"lake-inlet-{route['outlet_id']}"),'outlet_id':route['outlet_id'],'raw_uphill_edges':before,'conditional_stage_uphill_edges':after,'all_carve_cells':int(np.sum(h-cut>0)),'all_carve_max_cut_m':int(np.max(h-cut)),'mixed_carve_cells':int(np.sum(h-ground>0)),'mixed_max_cut_m':int(np.max(h-ground)),'storage_cells_on_path':int(mask.sum()),'storage_ids':sorted(set(map(int,dep[p[mask]]))),'mouth_ground_change_m':int(ground[-1]-h[-1]),'path':p.tolist(),'raw_m':h.tolist(),'all_carve_m':cut.tolist(),'mixed_ground_m':ground.tolist(),'conditional_stage_m':graded.tolist()})
assert not np.any(cuts[large]) and not np.any(cuts[~land.ravel()])
# Coarse local taper, not a river-width claim. Pin all path cells and preserve existing large depressions.
c=cuts.reshape(H,W)
spread=np.maximum.reduce([c,np.rint(ndimage.maximum_filter(c,size=3,mode=('nearest','wrap'))*.45).astype(np.int32),np.rint(ndimage.maximum_filter(c,size=5,mode=('nearest','wrap'))*.15).astype(np.int32)])
spread=np.where(land&~large.reshape(H,W)&~pinned.reshape(H,W),spread,c)
terrain=raw.astype(np.int32)-spread
assert np.all(terrain[land]>0) and np.array_equal(terrain[~land],raw[~land])
assert np.array_equal(terrain.ravel()[large],base[large])
# Rift depressions: elongated orientation interpolated from G04 line; taper smoothly to unchanged outer terrain.
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180;X,Y=np.meshgrid(lon,lat)
patches=[]
prior=terrain.copy()
for id,lo,la,axis_L,axis_W,azimuth,depth in [
    ('G04-L01',23.,11.,43.,13.,-13.,60.),
    ('G04-L02',21.,-9.,36.,10.,-14.,45.)]:
    dx=np.radians((X-lo+180)%360-180)*R*np.cos(np.radians(la));dy=np.radians(Y-la)*R
    a=np.radians(azimuth);along=dx*np.sin(a)+dy*np.cos(a);cross=dx*np.cos(a)-dy*np.sin(a)
    rho=np.sqrt((along/axis_L)**2+(cross/axis_W)**2)
    ring=(rho>=.82)&(rho<=1.12)&land
    mask=(rho<1)&land&~pinned.reshape(H,W)&~large.reshape(H,W)
    assert np.all(land[rho<1]) and ring.sum()>0
    rim=float(np.min(prior[ring]));bottom=rim-depth
    # Ensure interior lower than low rim, transition back to the original elevation near the margin.
    trans=np.clip((1-rho)/.45,0,1);trans=trans**2*(3-2*trans)
    target=bottom+depth*np.minimum(rho,1)**2
    lowering=np.rint(np.clip((prior-target)*trans,0,190)).astype(np.int32)
    lowering=np.where(mask,lowering,0);terrain-=lowering
    i=int(np.argmin(np.where(mask,terrain,np.iinfo(np.int32).max)))
    patches.append({'id':id,'center_lon_lat':[lo,la],'axes_half_length_width_km':[axis_L,axis_W],'azimuth_from_north_deg':azimuth,'nominal_depth_m':depth,'preliminary_rim_m':rim,'lowest_cell':i,'low_before_m':int(prior.flat[i]),'low_after_m':int(terrain.flat[i]),'modified_cells':int(np.count_nonzero(lowering)),'max_cut_m':int(lowering.max()),'patch_mask_cell_ids':np.flatnonzero(lowering).tolist()})
assert np.array_equal(terrain[~land],raw[~land]) and np.all(terrain[land]>0)
assert np.array_equal(terrain.ravel()[large],base[large]) and np.array_equal(terrain.ravel()[pinned],base[pinned]-cuts[pinned])
assert terrain.min()==raw.min() and terrain.max()==raw.max()
h=terrain.astype(np.int16);sha=hashlib.sha256(h.tobytes()).hexdigest()
np.savez_compressed(P/'elevation-candidate.npz',height_m=h,landmask=land,oceanmask=sea)
(P/'elevation-review.json').write_text(json.dumps({'integer_grid_sha256':sha,'source_sha256':wr['elevation_grid_sha256']},indent=2)+'\n')
r={'status':'conditional profiles and coarse terrain candidate, no rivers/lake water level adopted','grid':[W,H],'source_elevation_sha256':wr['elevation_grid_sha256'],'candidate_height_sha256':sha,'route_count_nonpolar':len(routes),'raw_uphill_edges_nonpolar':sum(x['raw_uphill_edges'] for x in rows),'all_carve_cells':int(np.count_nonzero(allcut)),'mixed_carve_cells':int(np.count_nonzero(cuts)),'all_carve_max_cut_m':int(allcut.max()),'mixed_max_cut_m':int(cuts.max()),'tapered_river_terrain_cells':int(np.count_nonzero(spread)),'protected_storage_components':sorted(protected_ids),'protected_storage_cells':int(np.sum(large)),'conditional_uphill_edges':profile_up,'changed_cells_total':int(np.sum(h!=raw)),'rift_patches':patches,'profiles':rows}
(P/'terrain-comparison.json').write_text(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
print({k:v for k,v in r.items() if k not in ('profiles','rift_patches')})
