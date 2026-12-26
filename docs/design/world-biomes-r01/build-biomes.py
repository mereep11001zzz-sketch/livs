#!/usr/bin/env python3
"""WORLD62: terrain + seasonal soil-water potential + hydrology habitat candidate.
Not formal Koeppen, measured soil, actual species distribution, or accepted ecology.
"""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy import ndimage
P=Path(__file__).resolve().parent;D=P.parent;Q=D/'world-water-terrain-r01';R=1250.
z=np.load(Q/'elevation-candidate.npz');z0=np.load(D/'world-elevation-r01/elevation-candidate.npz');w=np.load(Q/'routed/watershed-candidate.npz')
c=np.load(D/'world-climate-fronts-r01/balanced/climate-candidate.npz');s=np.load(D/'world-water-network-r01/seasonal-water.npz');lr=json.load(open(D/'world-lake-balance-r01/lake-balance-review.json'));sr=json.load(open(D/'world-lake-balance-r01/shallow-balance-review.json'))
h=z['height_m'];L=z['landmask'];O=z['oceanmask'];J=~(L|O);H,W=L.shape;A=4*np.pi*R**2/L.size
assert np.array_equal(L,z0['landmask']) and np.array_equal(O,z0['oceanmask'])
assert hashlib.sha256(h.tobytes()).hexdigest()==lr['source_terrain_sha256']
assert hashlib.sha256(w['outlet_id'].tobytes()).hexdigest()==lr['source_outlet_sha256']
assert np.array_equal(c['land_fraction'],s['land_fraction'])
ids=np.flatnonzero(L.ravel());iy=ids//W;ix=ids%W;ci=(iy//5,ix//5)
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
hv=h.ravel()[ids].astype(np.float32)
# Original climate elevation source at 5x5 blocks; local temperature anomaly for elevation only.
land_h0=np.where(L,z0['height_m'],0).reshape(H//5,5,W//5,5).mean((1,3))/np.maximum(c['land_fraction'],1e-12)
T=c['temperature'][:,ci[0],ci[1]].astype(np.float32)-.006*(hv-land_h0[ci]).astype(np.float32)
rain=c['precip'][:,ci[0],ci[1]].astype(np.float32)
snow=s['snowfall'][:,ci[0],ci[1]]/c['land_fraction'][ci];melt=s['melt'][:,ci[0],ci[1]]/c['land_fraction'][ci]
liq=np.maximum(0,rain-snow+melt).astype(np.float32)
# Relief/erosion/deposition potential only; no lithology, soil age or texture is asserted.
dx=(2*R*np.arcsin(np.cos(np.radians(lat))*np.sin(np.pi/W)))[:,None]*1000
dy=(R*np.abs(np.diff(np.radians(lat))))*1000
hf=h.astype(np.float32)
left=np.roll(L,1,1);right=np.roll(L,-1,1)
g1=np.where(left,np.abs(hf-np.roll(hf,1,1))/dx,0);g2=np.where(right,np.abs(np.roll(hf,-1,1)-hf)/dx,0)
gx=np.maximum(g1,g2);gy=np.zeros_like(hf);ns=np.abs(np.diff(hf,axis=0))/dy[:,None]*(L[1:]&L[:-1]);gy[1:]=ns;gy[:-1]=np.maximum(gy[:-1],ns);slope=np.hypot(gx,gy)
# Deposition potential near a major drainage line and gentle terrain. Not verified floodplain.
reach=(w['accum_cells']*A>=1000)&L
near=ndimage.maximum_filter(reach.astype(np.uint8),size=3,mode=('nearest','wrap')).astype(bool)&L
alluv=near.ravel()[ids]&(slope.ravel()[ids]<.045)
capnp=np.clip(30+70*np.exp(-slope.ravel()[ids]/.085)+25*alluv-12*(hv>3000),15,125).astype(np.float32)
# Potential growing-water demand; game-design proxy and not measured PET.
need=(128*np.clip(.20+.055*np.maximum(T+4,0),.10,2.6)*np.clip((T+5)/10,.15,1)).astype(np.float32)
warm=T.max(0);cold=T.min(0);annual=rain.sum(0);pmin=rain.min(0)
grow=T>5;gneed=np.where(grow,need,0).sum(0)
def soil(cap):
    storage=np.zeros(len(ids),np.float32)
    for year in range(6):
        sat=[];ratio=[];run=[];err=0.
        for j in range(4):
            old=storage.copy();avail=old+liq[j]
            uptake=np.minimum(need[j],avail)
            remain=avail-uptake
            excess=np.maximum(remain-cap,0);storage=remain-excess
            check=np.abs(old+liq[j]-uptake-excess-storage).max();err=max(err,float(check))
            sat.append(storage/np.maximum(cap,.01));ratio.append(uptake/np.maximum(need[j],.001));run.append(excess)
        assert err<.001
    sat=np.stack(sat);ratio=np.stack(ratio);actual=(np.where(grow,ratio*need,0).sum(0)/np.maximum(gneed,.001))
    dry=np.sum(grow&(ratio<.6),axis=0)
    return actual,dry,sat.max(0),err
# Named ecological potential categories, not taxa or formal climate classification.
names=['海洋','熱帯湿潤林','熱帯季節林・サバンナ','暖温帯季節林・草地','温帯湿潤林','温帯混交林','草原・森林移行帯','半乾燥草原・低木','乾燥・砂漠','冷温帯・北方林','高山・ツンドラ','寒冷・氷雪気候']
def classify(actual,dry):
    # Important: distinct seasonal demand; no per-region choice, fixed shared rules.
    code=np.full(len(ids),5,np.uint8)
    coldforest=(warm>=10)&(warm<20)&(cold<-10)&(annual>=200)
    code[coldforest]=9
    temper=(warm>=10)&~coldforest
    code[temper&(annual>=1000)&(pmin>=85)&(actual>=.75)]=4
    # Seasonally continental woodland/grass ecotone rather than asserting fire-maintained grassland.
    code[temper&((annual<600)|((warm-cold>=25)&(annual<850)&(warm>=20))|(actual<.72))]=6
    code[temper&(annual<450)&(actual<.84)]=7
    code[temper&(annual<250)]=8
    season=(warm>=20)&(cold>=10)&(annual>=450)&(dry>=1)
    code[season]=3
    trop=(cold>=18)&(warm>=20)
    code[trop&(annual>=1200)&(pmin>=120)&(actual>=.8)]=1
    code[trop&~((annual>=1200)&(pmin>=120)&(actual>=.8))&(annual>=450)]=2
    code[trop&(annual<450)]=7;code[trop&(annual<250)]=8
    # Cold limits applied after moisture categories; ice climate not actual ice thickness.
    code[warm<10]=10;code[warm<=0]=11
    return code
actual,dry,sat,err=soil(capnp);b=classify(actual,dry)
lo=classify(*soil(capnp*.70)[:2]);hi=classify(*soil(capnp*1.30)[:2])
uncertain=(lo!=b)|(hi!=b)
def full(x,dtype,default=0):
    a=np.full(L.size,default,dtype);a[ids]=x;return a.reshape(H,W)
B=full(b,np.uint8);U=full(uncertain,np.uint8);C=full(capnp,np.float32)
# The native cell habitat layer is a separate overlay (R04 original water mask unchanged).
# 1 original inland water, 2 robust deep water candidate, 3 shallow/seasonal wetting potential,
# 4 unresolved larger basin, 5 independent shallow comparison location. Never infer wetland vegetation.
hydro=np.zeros(L.shape,np.uint8);hydro[J]=1
d=ndimage.label((w['diagnostic_spill_m']>h)&L)[0]
# These selected component IDs are verified away from periodic seam by matching source capacity.
hydro_rows=[];ref=next(x for x in lr['runs'] if x['scenario']=='reference' and x['initial']=='dry')
for a in lr['comparison']:
    comp=a['component'];m=d==comp;assert abs(m.sum()*A-a['max_area_km2'])<1e-8
    q=[x['results'][a['id']] for x in lr['runs']]
    row={'id':a['id'],'component':comp,'status':'stable comparison' if a['all_runs_site_stable'] else 'unresolved stage'}
    if a['all_runs_site_stable']:
        mn=min(t['min_stage_m'] for t in q);mx=max(t['max_stage_m'] for t in q)
        # Always deep water across modeled cases vs shallow/wet-dry margin. Not ecological confirmation.
        core=m&(h<mn-2);margin=m&(h<mx)&~core;hydro[core]=2;hydro[margin]=3
        row.update({'conservative_core_km2':float(core.sum()*A),'shallow_or_variable_margin_km2':float(margin.sum()*A),'stage_sensitivity_range_m':[float(mn),float(mx)]})
    else:
        hydro[m]=4;row['unresolved_capacity_footprint_km2']=float(m.sum()*A)
    hydro_rows.append(row)
for a in sr['comparison']:
    m=d==a['component'];assert abs(m.sum()*A-a['max_area_km2'])<1e-8
    # independent smaller cases not counted as simultaneous lakes; keep distinct class
    hydro[m]=5
    hydro_rows.append({'id':a['id'],'status':'independent shallow test','classes':a['classes'],'area_km2':float(m.sum()*A)})
# Polar/ice unresolved basins not classified as lake surfaces.
# A water association candidate (not inundation) records nearby channels on gentle ground.
flood=full(alluv,np.uint8)
# Recheck all 17 sites as pre-defined ecological expectation groups; independent from climate PASS.
targets=json.load(open(D/'world-climate-fronts-r01/balanced/calibration-review.json'))['candidate']
expect={'C1-S':[2,3,6],'C1-P':[10,11],'C1-I':[3,4,5],'C1-N':[9,10],'C2-M':[5,9,6],'C2-S':[4,5,6],'C3-T':[1],'C3-D':[7,8],'C3-S':[6,7,3,2],'C4-P':[6,7],'C4-W':[10,11],'C5-T':[1,2],'C5-S':[6,7],'C6-D':[7,8],'C6-E':[3,4,5,6],'C7-I':[11],'C7-C':[10,11]}
rows=[];phi=np.radians(lat[iy]);lam=np.radians(lon[ix])
for t in targets:
    x,y=np.radians(t['lon_lat']);dist=2*R*np.arcsin(np.sqrt(np.clip(np.sin((phi-y)/2)**2+np.cos(phi)*np.cos(y)*np.sin((lam-x)/2)**2,0,1)))
    sel=dist<=t['radius_km'];assert sel.any()
    counts=np.bincount(b[sel],minlength=len(names))
    desired=expect[t['id']];match=float(counts[desired].sum()/sel.sum())
    rows.append({'id':t['id'],'name':t['name'],'lon_lat':t['lon_lat'],'radius_km':t['radius_km'],'land_cells':int(sel.sum()),'expected_code':desired,'expected_share':match,'screen_pass':bool(match>=.5),'dominant_code':int(np.argmax(counts)),'class_shares':{names[i]:float(q/sel.sum()) for i,q in enumerate(counts) if q},'soil_capacity_mean_mm_proxy':float(capnp[sel].mean()),'growing_water_satisfaction':float(actual[sel].mean()),'growing_dry_seasons_mean':float(dry[sel].mean()),'soil_sensitivity_share':float(uncertain[sel].mean())})
# Exact mask and all terrestrial codes. Separate hydrology mask does not rewrite terrain.
assert np.all(B[L]>0) and np.all(B[~L]==0) and np.all(hydro[J]==1) and np.all(hydro[O]==0)
assert np.all((hydro<=1)|L)
np.savez_compressed(P/'biome-candidate.npz',landmask=L,terrestrial_code=B,soil_capacity_mm_proxy=C,soil_sensitivity=U,water_habitat_overlay=hydro,river_deposition_potential=flood)
result={'status':'provisional habitat potential; four seasonal inputs, land soil water proxy; no actual vegetation, parent material, species, or formal climate classification','source_W61_commit':'9bba86a566896960a77f4d2116c39c94c227d802','source_height_sha256':lr['source_terrain_sha256'],'source_outlet_sha256':lr['source_outlet_sha256'],'land_cells':int(L.sum()),'grid':[W,H],'biome_names':names,'category_area_km2':{names[i]:float(np.sum(b==i)*A) for i in range(1,len(names))},'soil_capacity_proxy_mm_range':[float(capnp.min()),float(capnp.max())],'soil_sensitivity_changed_cells':int(uncertain.sum()),'soil_sensitivity_changed_share':float(uncertain.mean()),'soil_bucket_max_residual_mm':err,'hydrology_overlay_area_km2':{str(i):float((hydro==i).sum()*A) for i in range(1,6)},'water_rows':hydro_rows,'representative_region_screen_count':sum(t['screen_pass'] for t in rows),'representative_regions':rows,'hashes':{k:hashlib.sha256(v.tobytes()).hexdigest() for k,v in [('terrestrial_code',B),('soil_capacity_mm_proxy',C),('soil_sensitivity',U),('water_habitat_overlay',hydro)]}}
(P/'biome-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print({k:v for k,v in result.items() if k not in ('representative_regions','water_rows')})
for t in rows:print(t['id'],names[t['dominant_code']],round(t['expected_share'],3),t['screen_pass'],round(t['soil_sensitivity_share'],3))
