#!/usr/bin/env python3
"""Recomputed geometry and seasonal potential supply to protected and new depressions.
Land-runoff input is a model proxy, not an actual lake balance; no lake E, groundwater, overflow or water level predicted.
"""
import json,hashlib
from pathlib import Path
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent;D=P.parent
r=json.load(open(P/'terrain-comparison.json'));orig=np.load(D/'world-elevation-r01/elevation-candidate.npz');z=np.load(P/'elevation-candidate.npz');old=np.load(D/'world-watersheds-r01/watershed-candidate.npz');new=np.load(P/'routed/watershed-candidate.npz')
water=np.load(D/'world-water-network-r01/seasonal-water.npz');wr=json.load(open(D/'world-watersheds-r01/watershed-review.json'));nr=json.load(open(P/'routed/watershed-review.json'))
land=z['landmask'];H,W=land.shape;area=4*np.pi*1250**2/land.size;N=land.size
assert all(np.array_equal(z[k],orig[k]) for k in ('landmask','oceanmask'))
assert np.array_equal(z['height_m'][~land],orig['height_m'][~land])
for k in ('next_cell','outlet_id','accum_cells','diagnostic_spill_m'):
    assert hashlib.sha256(new[k].ravel().tobytes()).hexdigest()==nr['grid_output_hashes'][k]
assert nr['land_cells']==wr['land_cells'] and nr['land_unassigned']==0 and nr['invalid_order_edges']==0
assert nr['terminal_accumulation_sum']==wr['terminal_accumulation_sum']
a=old['outlet_id'].ravel();b=new['outlet_id'].ravel();lf=land.ravel();h=z['height_m'].ravel();f=new['diagnostic_spill_m'].ravel();to=new['next_cell'].ravel();ac=new['accum_cells'].ravel()
def wrap_labels(mask):
    lab,n=ndimage.label(mask);parent=np.arange(n+1,dtype=np.int32)
    def root(x):
        while x!=parent[x]:x=parent[x]
        return x
    for a,b in zip(lab[:,0],lab[:,-1]):
        if a and b:parent[root(a)]=root(b)
    return np.array([root(i) for i in range(n+1)],np.int32)[lab]
dep=wrap_labels(((f>h)&lf).reshape(H,W)).ravel()
depbefore=wrap_labels((old['diagnostic_spill_m']>orig['height_m'])&land).ravel()
protected=[];tags=np.zeros(N,np.int16);comp_info=[]
for item in wr['largest_storage_patches']:
    k=item['id'];sel=depbefore==k
    assert np.array_equal(h[sel],orig['height_m'].ravel()[sel])
    u,c=np.unique(dep[sel],return_counts=True);knew=int(u[np.argmax(c)])
    matched=(dep==knew)&(dep>0)
    protected.append({'old_id':k,'new_id':knew,'old_area_km2':int(sel.sum())*area,'new_area_km2':int(matched.sum())*area,'retained_fraction':float(np.sum(sel&matched)/sel.sum()),'old_spill_m':int(old['diagnostic_spill_m'].ravel()[sel].min()),'new_min_spill_m':int(f[matched].min()) if matched.any() else None,'old_volume_km3':float(np.sum(old['diagnostic_spill_m'].ravel()[sel]-h[sel])*area/1000),'new_volume_km3':float(np.sum(f[matched]-h[matched])*area/1000)})
    if matched.any() and knew not in [q['component'] for q in comp_info]:comp_info.append({'name':f'preserved-{k}','component':knew})
rift=[]
for patch in r['rift_patches']:
    i=patch['lowest_cell'];k=int(dep[i]);assert k>0
    sel=dep==k;level=np.unique(f[sel]);assert len(level)==1,level
    assert np.all(h[sel]<level[0])
    item={'id':patch['id'],'component':k,'lowest_m':int(h[i]),'spill_m':int(level[0]),'max_depth_to_spill_m':int((f[sel]-h[sel]).max()),'max_footprint_km2':int(sel.sum())*area,'volume_to_spill_km3':float(np.sum(f[sel]-h[sel])*area/1000),'stage_curve':[{'stage_m':int(l),'area_km2':float(np.sum(h[sel]<l)*area),'volume_km3':float(np.maximum(l-h[sel],0).sum()*area/1000)} for l in np.linspace(h[sel].min(),level[0],5).round().astype(int)],'terminal_ids':sorted(map(int,np.unique(b[sel])))}
    assert (depbefore[i]==0),'not new depression'
    rift.append(item);comp_info.append({'name':patch['id'],'component':k})
assert len(set(x['component'] for x in rift))==len(rift)
# First storage component encountered by each terrain cell, downstream-to-upstream ordering.
# Do not double count runoff among these candidate reservoirs; downstream releases unresolved.
for j,comp in enumerate(comp_info,1):tags[dep==comp['component']]=j
ids=np.flatnonzero(lf);order=ids[np.argsort(ac[ids],kind='stable')[::-1]]
for i in order:
    if tags[i]==0 and to[i]>=0:tags[i]=tags[to[i]]
ci=(ids//W//5)*(W//5)+(ids%W//5);den=water['land_fraction'].ravel()[ci]
vol=np.stack([np.bincount(tags[ids],weights=v.ravel()[ci]/den*area/1e6,minlength=len(comp_info)+1) for v in water['runoff']])
assert np.allclose(vol.sum(1),water['runoff'].sum((1,2))*25*area/1e6,atol=1e-8,rtol=1e-12)
for j,c in enumerate(comp_info,1):
    # Exclude runoff on possible flooded footprint from external catchment input.
    cells=ids[tags[ids]==j];outside=cells[dep[cells]!=c['component']];ic=(outside//W//5)*(W//5)+(outside%W//5);dd=water['land_fraction'].ravel()[ic]
    ext=np.array([np.sum(v.ravel()[ic]/dd)*area/1e6 for v in water['runoff']])
    assert np.all(ext<=vol[:,j]+1e-9)
    c.update({'first_storage_catchment_km2':float(len(cells)*area),'seasonal_total_potential_km3':vol[:,j].tolist(),'seasonal_external_land_runoff_potential_km3':ext.tolist(),'annual_external_land_runoff_potential_km3':float(ext.sum()),'footprint_land_runoff_potential_km3':(vol[:,j]-ext).tolist()})
for item in rift:item['water_input']=next(x for x in comp_info if x['name']==item['id'])
# Recompute selected main branches from each unchanged original terminal, independent of pre-fitted profiles.
def nb(i):
    y,x=divmod(int(i),W)
    return [yy*W+xx%W for yy in (y-1,y,y+1) if 0<=yy<H for xx in (x-1,x,x+1) if yy!=y or xx!=x]
rows=[]
prior=json.load(open(D/'world-water-network-r01/water-network-review.json'))
for ch in prior['channels']+[x['main_inlet'] for x in prior['inland_water'] if 'main_inlet' in x]:
    if ch['continent_group']=='C7':continue
    k=ch['outlet_id'];p=np.array(ch['mainstem_cell_ids']);terminal=int(p[-1]);q=[terminal]
    assert b[terminal]==k and to[terminal]==-1
    while True:
        ns=[i for i in nb(q[-1]) if to[i]==q[-1]]
        if not ns:break
        q.append(max(ns,key=lambda j:(int(ac[j]),int(h[j]),-j)))
    q=np.array(q[::-1]);assert np.all(to[q[:-1]]==q[1:]) and np.all(b[q]==k)
    oc=a==k;nc=b==k
    rows.append({'id':ch.get('id',f'inlet-{k}'),'outlet_id':k,'old_source_same_terminal':bool(b[p[0]]==k),'old_path_terminal_unchanged':bool(np.all(b[p]==k)),'old_basin_retained_fraction':float(np.sum(oc&nc)/np.sum(oc)),'old_area_km2':float(np.sum(oc)*area),'new_area_km2':float(np.sum(nc)*area),'old_raw_uphill_edges':ch['raw_uphill_segments'],'new_path_raw_uphill_edges':int(np.sum(np.diff(h[q])>0)),'new_path_spill_nonascending':bool(np.all(np.diff(f[q])<=0)),'new_path_cell_ids':q.tolist()})
assert all(x['new_path_spill_nonascending'] for x in rows)
assert all(x['old_source_same_terminal'] for x in rows)
assert {x['outlet_id'] for x in rows if x['outlet_id'] in [1994070,1622184,1553365]}=={1994070,1622184,1553365}
summary={'status':'local geometric candidate; conditional storage and spill-stage, not actual lakes/rivers or physical climate rerun','source_height_sha256':r['source_elevation_sha256'],'new_height_sha256':r['candidate_height_sha256'],'source_outlet_hash':wr['grid_output_hashes']['outlet_id'],'candidate_outlet_hash':nr['grid_output_hashes']['outlet_id'],'land_cells':int(lf.sum()),'outlet_assignment_changed_cells':int(np.sum((a!=b)&lf)),'selected_source_terminal_match':sum(x['old_source_same_terminal'] for x in rows),'nonpolar_route_count':len(rows),'min_old_basin_retained_fraction':min(x['old_basin_retained_fraction'] for x in rows),'new_path_raw_uphill_edges':sum(x['new_path_raw_uphill_edges'] for x in rows),'new_path_spill_all_nonascending':True,'mask_exact':True,'prior_largest_storage':protected,'new_rift':rift,'storage_input_candidates':comp_info,'rows':rows,'seasonal_potential_budget_conserved':True,'climate_input':'WORLD58 fixed seasonal input; no new air-flow or temperature calculation; lake evaporation and sub-ground storage not calculated'}
(P/'local-terrain-review.json').write_text(json.dumps(summary,ensure_ascii=False,separators=(',',':'))+'\n')
print({k:v for k,v in summary.items() if k not in ['prior_largest_storage','new_rift','storage_input_candidates','rows']})
for x in rift:print(x['id'],x['max_footprint_km2'],x['volume_to_spill_km3'],x['water_input'])
print('storage overlap min',min(x['retained_fraction'] for x in protected))
