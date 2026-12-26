#!/usr/bin/env python3
"""WORLD71 local nature replay and delta; fixed WORLD58 seasonal atmosphere, no claim of atmospheric re-solve."""
from pathlib import Path
import json,hashlib
import numpy as np
from scipy import ndimage as ndi
P=Path(__file__).resolve().parent;D=P.parent;R=1250.
p=np.load(P/'island-patch.npz');rep=json.loads((P/'island-review.json').read_text());y0,y1,x0,x1=map(int,p['crop']);sl=np.s_[y0:y1,x0:x1]
E=np.load(D/'world-water-terrain-r01/elevation-candidate.npz');z0=np.load(D/'world-elevation-r01/elevation-candidate.npz');w=np.load(D/'world-water-terrain-r01/routed/watershed-candidate.npz')
sd=np.load(D/'world-soil-r01/soil-candidate.npz');rs=np.load(D/'world-resources-r01/resources-candidate.npz');a=np.load(D/'world-borders-r01/atlas-candidate.npz')['territorial_index']
c=np.load(D/'world-climate-fronts-r01/balanced/climate-candidate.npz');s=np.load(D/'world-water-network-r01/seasonal-water.npz')
L=E['landmask'];H,W=L.shape;A=4*np.pi*R*R/L.size;old=a[sl]==8;new=p['territorial_index']==8;changed=p['cut_mask']|p['added_mask'];rec=p['newly_sea_from_inland_mask']
assert np.array_equal(c['land_fraction'],s['land_fraction'])
old_local=L[sl];newL=L.copy();newL[sl]=p['landmask'];new_coarse=newL.reshape(H//5,5,W//5,5).mean((1,3))
old_coarse=L.reshape(H//5,5,W//5,5).mean((1,3))
assert np.max(abs(old_coarse-c['land_fraction']))<1e-6
co_change=new_coarse!=old_coarse
# Temperature references: existing native locations use the original coarse field and original
# coarse land-elevation mean, new islets use nearest prior Minashiro land donor; no land forcing
# invented from empty ocean cells. Compare only candidate fixed climate, not altered atmospheric wind.
land_h0=np.where(L,z0['height_m'],0).reshape(H//5,5,W//5,5).mean((1,3))/np.maximum(c['land_fraction'],1e-12)
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
dx=(2*R*np.arcsin(np.cos(np.radians(lat))*np.sin(np.pi/W)))[y0:y1,None]*1000
dy=(R*np.abs(np.diff(np.radians(lat))))[y0:y1-1]*1000
features=json.load(open(D/'world-geography-structure-r01/zones.json'))['features']
G={f['id']:f['points'] for f in features if f['id']!='G11'}
i0,i1=ndi.distance_transform_edt(~old,return_distances=False,return_indices=True)
def evaluate(mask,land,ocean,h,acc,hyd,use_donor):
    yi,xi=np.where(mask);gy=yi+y0;gx=xi+x0;hv=h[mask].astype(np.float32);vlat=lat[gy];vlon=lon[gx]
    dy0=gy.copy();dx0=gx.copy()
    if use_donor:
        added=p['added_mask'][mask]
        dy0[added]=i0[yi[added],xi[added]]+y0;dx0[added]=i1[yi[added],xi[added]]+x0
    ci=(dy0//5,dx0//5);assert np.all(c['land_fraction'][ci]>0)
    T=c['temperature'][:,ci[0],ci[1]].astype(np.float32)-.006*(hv-land_h0[ci]).astype(np.float32)
    rain=c['precip'][:,ci[0],ci[1]].astype(np.float32)
    snow=s['snowfall'][:,ci[0],ci[1]]/c['land_fraction'][ci];melt=s['melt'][:,ci[0],ci[1]]/c['land_fraction'][ci]
    liq=np.maximum(0,rain-snow+melt).astype(np.float32)
    hh=h.astype(np.float32);lg=np.roll(land,1,1);rg=np.roll(land,-1,1)
    g1=np.where(lg,np.abs(hh-np.roll(hh,1,1))/dx,0);g2=np.where(rg,np.abs(np.roll(hh,-1,1)-hh)/dx,0)
    gx0=np.maximum(g1,g2);gy0=np.zeros_like(hh);ns=np.abs(np.diff(hh,axis=0))/dy[:,None]*(land[1:]&land[:-1]);gy0[1:]=ns;gy0[:-1]=np.maximum(gy0[:-1],ns)
    slope=np.hypot(gx0,gy0)[mask]
    near=ndi.maximum_filter(((acc*A>=1000)&land).astype(np.uint8),size=3,mode=('nearest','wrap')).astype(bool)&land
    alluv=near[mask]&(slope<.045)
    need=(128*np.clip(.20+.055*np.maximum(T+4,0),.10,2.6)*np.clip((T+5)/10,.15,1)).astype(np.float32)
    warm=T.max(0);cold=T.min(0);annual=rain.sum(0);pmin=rain.min(0);grow=T>5;gneed=np.where(grow,need,0).sum(0)
    def distance(points):
        v=np.full(len(yi),np.inf,np.float32)
        for a,b in zip(points[:-1],points[1:]):
            cx=np.cos(np.radians((a[1]+b[1])/2));x=((vlon-a[0]+180)%360-180)*cx;y=vlat-a[1]
            bx=((b[0]-a[0]+180)%360-180)*cx;by=b[1]-a[1]
            t=np.clip((x*bx+y*by)/(bx*bx+by*by),0,1);v=np.minimum(v,np.hypot(x-bx*t,y-by*t)*np.pi*R/180)
        return v
    dm={k:distance(v) for k,v in G.items()}
    young=np.minimum.reduce([dm[x] for x in ['G01','G05','G07']]);aged=np.minimum.reduce([dm[x] for x in ['G03','G06','G08','G09']])
    mat=np.ones(len(yi),np.uint8)
    mat[(aged<100)&(hv>100)]=2;mat[(young<85)&(hv>300)]=3
    mat[((dm['G02']<65)&(vlon>110))|((dm['G04']<45)&(hv>350))]=4
    mat[(np.abs(vlat)>55)&(warm<15)&(hv>50)]=6;mat[alluv&(hv<1800)]=5
    depth0=np.array([0,.9,1.1,.55,.85,1.35,.35,0],np.float32)[mat]
    frac=np.array([0,.12,.14,.09,.14,.16,.10,0],np.float32)[mat]
    st0=np.array([0,.18,.18,.42,.25,.08,.4,0],np.float32)[mat]
    depth=depth0*(.25+.75*np.exp(-slope/.085))*np.clip((warm+4)/14,.30,1);stone=np.clip(st0+.22*(1-np.exp(-slope/.10)),0,.8)
    cap=(1000*depth*frac*(1-stone)).astype(np.float32)
    storage=np.zeros(len(yi),np.float32)
    for year in range(6):
        ratios=[];excesses=[];err=0.
        for j in range(4):
            oldstock=storage.copy();avail=oldstock+liq[j];up=np.minimum(need[j],avail);rem=avail-up;ex=np.maximum(rem-cap,0);storage=rem-ex
            err=max(err,float(np.abs(oldstock+liq[j]-up-ex-storage).max()));ratios.append(up/np.maximum(need[j],.001));excesses.append(ex)
    assert err<.001
    ratio=np.stack(ratios);actual=np.where(grow,ratio*need,0).sum(0)/np.maximum(gneed,.001);dry=np.sum(grow&(ratio<.6),axis=0)
    code=np.full(len(yi),5,np.uint8);coldforest=(warm>=10)&(warm<20)&(cold<-10)&(annual>=200);code[coldforest]=9
    temper=(warm>=10)&~coldforest
    code[temper&(annual>=1000)&(pmin>=85)&(actual>=.75)]=4
    code[temper&((annual<600)|((warm-cold>=25)&(annual<850)&(warm>=20))|(actual<.72))]=6
    code[temper&(annual<450)&(actual<.84)]=7;code[temper&(annual<250)]=8
    code[(warm>=20)&(cold>=10)&(annual>=450)&(dry>=1)]=3
    trop=(cold>=18)&(warm>=20);code[trop&(annual>=1200)&(pmin>=120)&(actual>=.8)]=1;code[trop&~((annual>=1200)&(pmin>=120)&(actual>=.8))&(annual>=450)]=2
    code[trop&(annual<450)]=7;code[trop&(annual<250)]=8;code[warm<10]=10;code[warm<=0]=11
    # WORLD65 resource context; water proximity is geometry, not actual supply.
    surface=(hyd==1)|(hyd==2);risk=np.isin(hyd,[3,4,5])[mask]
    def near3(v):return ndi.maximum_filter(v.astype(np.uint8),size=7,mode=('nearest','wrap')).astype(bool)[mask]
    waternear=near3(surface);rivernear=near3((acc*A>=1000)&land);coastnear=near3(ocean)
    usable=(hyd[mask]!=2);terrain=(slope<=.035)&(depth>=.45)&usable&~risk;thermal=(warm>=15)&(grow.sum(0)>=2)
    rainfed=terrain&thermal&(actual>=.75)&(dry<=1);limited=terrain&thermal&~rainfed;irrig=limited&(waternear|rivernear)
    farm=rainfed&(waternear|rivernear)
    forest=usable&~risk&(np.isin(code,[1,4,5,9])|(np.isin(code,[2,3,6])&(actual>=.80)&(depth>=.5)))&(depth>=.3)&(slope<.18)
    grazing=usable&~risk&np.isin(code,[2,3,6,7])&(warm>=10)&(slope<.10)&(actual>=.45)
    arc=np.minimum(dm['G02'],dm['G07'])<65;orogen=np.minimum(dm['G01'],dm['G05'])<65;oldbase=np.minimum.reduce([dm[k] for k in ['G03','G06','G08','G09']])<65;rift=dm['G04']<60
    prospect=(arc.astype(np.uint8)+2*orogen+4*oldbase+8*rift)*usable
    result={k:v for k,v in [('temperature_seasonal_C',T),('precip_seasonal_mm',rain),('soil_material',mat),('root_depth_m',depth),('fine_earth_fraction',frac),('stone_fraction',stone),('soil_capacity_mm',cap),('vegetation_potential',code),('water_satisfaction',actual),('slope',slope),('rainfed',rainfed),('water_limited',limited),('irrigation_context',irrig),('agricultural_settlement_context',farm),('forest_potential',forest),('grazing_potential',grazing),('prospect_bits',prospect),('coast_near',coastnear),('waterbody_near',waternear),('drainage_near',rivernear),('excess_seasonal_mm',np.stack(excesses))]}
    summary={'cells':len(yi),'temperature_min_C':float(T.min()),'temperature_max_C':float(T.max()),'annual_precip_min_mm':float(annual.min()),'annual_precip_max_mm':float(annual.max()),'mean_soil_capacity_mm':float(cap.mean()),'mean_water_satisfaction':float(actual.mean()),'vegetation_counts':{str(int(k)):int((code==k).sum()) for k in np.unique(code)},'rainfed_cells':int(rainfed.sum()),'water_limited_cells':int(limited.sum()),'irrigation_context_cells':int(irrig.sum()),'farm_context_cells':int(farm.sum()),'forest_potential_cells':int(forest.sum()),'grazing_potential_cells':int(grazing.sum()),'seasonal_excess_km3_proxy':[float(x.sum()*A/1e6) for x in excesses],'bucket_max_residual_mm':err}
    return result,summary
oldhyd=sd['water_overlay'][sl].copy();newhyd=oldhyd.copy();newhyd[changed|rec]=0
oldacc=w['accum_cells'][sl].copy();newacc=oldacc.copy();newacc[old|new]=p['accum_cells'][old|new]
b,bs=evaluate(old,L[sl],E['oceanmask'][sl],E['height_m'][sl],oldacc,oldhyd,False)
n,nsum=evaluate(new,p['landmask'],p['oceanmask'],p['height_m'],newacc,newhyd,True)
replay={'material_mismatch':int(np.count_nonzero(b['soil_material']!=sd['material'][sl][old])),'capacity_max_abs_mm':float(np.max(abs(b['soil_capacity_mm']-sd['capacity_mm'][sl][old]))),'vegetation_mismatch':int(np.count_nonzero(b['vegetation_potential']!=sd['vegetation_potential'][sl][old]))}
for k in ['rainfed','water_limited','irrigation_context','agricultural_settlement_context','forest_potential','grazing_potential']:replay[k+'_mismatch']=int((b[k]!=rs[k][sl][old]).sum())
print('baseline replay',replay)
assert replay['material_mismatch']==replay['vegetation_mismatch']==0 and replay['capacity_max_abs_mm']<1e-3 and all(v==0 for k,v in replay.items() if k.endswith('_mismatch'))
# Updated C1-I native ecological screen plus fixed forcing climate screen, compare actual same geographic area.
t=next(x for x in json.load(open(D/'world-climate-fronts-r01/balanced/calibration-review.json'))['candidate'] if x['id']=='C1-I')
lon0,lat0=np.radians(t['lon_lat']);phi=np.radians(lat[y0:y1,None]);lam=np.radians(lon[None,x0:x1]);dist=2*R*np.arcsin(np.sqrt(np.clip(np.sin((phi-lat0)/2)**2+np.cos(phi)*np.cos(lat0)*np.sin((lam-lon0)/2)**2,0,1)))
site=dist<=t['radius_km'];assert not np.any(site[[0,-1],:]) and not np.any(site[:,[0,-1]])
oc=sd['vegetation_potential'][sl].copy();nc=oc.copy();nc[old&~new]=0;nc[new]=n['vegetation_potential']
screen={'old_land_cells':int((site&old_local).sum()),'new_land_cells':int((site&p['landmask']).sum()),'old_temperate_share':float((np.isin(oc,[3,4,5])&site&old_local).sum()/max(1,(site&old_local).sum())),'new_temperate_share':float((np.isin(nc,[3,4,5])&site&p['landmask']).sum()/max(1,(site&p['landmask']).sum()))}
screen['local_ecology_pass']=screen['new_temperate_share']>=.5
# weighted climate check over the same old calibrated coarse sample (land fraction changes only),
# preserve forcing T/P from WORLD58; this is NOT atmosphere re-run.
clat=lat[2::5];clon=lon[2::5];PH,LAM=np.meshgrid(np.radians(clat),np.radians(clon),indexing='ij')
dc=2*R*np.arcsin(np.sqrt(np.clip(np.sin((PH-lat0)/2)**2+np.cos(PH)*np.cos(lat0)*np.sin((LAM-lon0)/2)**2,0,1)))
q=dc<=t['radius_km'];weight=new_coarse[q]
TP=(c['temperature'][:,q]*weight).sum(axis=1)/weight.sum();PP=(c['precip'][:,q]*weight).sum(axis=1)/weight.sum()
screen['coarse_fixed_forcing_temp_C']=TP.tolist();screen['coarse_fixed_forcing_precip_mm']=PP.tolist();screen['coarse_fixed_forcing_pass']=bool(600<=PP.sum()<=2400 and 15<=TP.max()<=32 and -10<=TP.min()<=15)
assert screen['local_ecology_pass'] and screen['coarse_fixed_forcing_pass']
# Local candidate arrays only; replace N08 land values, erase removed land, record newly connected inland-water mask.
out={'crop':p['crop'],'island_mask':new,'water_overlay':newhyd}
for k,v in n.items():
 if v.ndim==1:
  q=np.zeros(new.shape,v.dtype);q[new]=v
 else:
  q=np.zeros((v.shape[0],*new.shape),v.dtype);q[:,new]=v
 out[k]=q
np.savez_compressed(P/'nature-patch.npz',**out)
result=dict(status='local ecology and resource context under fixed WORLD58 seasonal forcing; not global coupled atmosphere/ocean rerun',old_replay=replay,old=bs,new=nsum,coarse_land_fraction_changed_cells=int(co_change.sum()),coarse_land_fraction_delta_range=[float((new_coarse-old_coarse)[co_change].min()),float((new_coarse-old_coarse)[co_change].max())],C1_I_screen=screen,remaining_global_climate_and_ocean_recalibration=True,actual_water_supply_verified=False,channel_navigability_verified=False,new_island_climate_data='nearest old Minashiro land donor plus local elevation lapse correction',reconnected_inland_water_overlay_cleared=int(rec.sum()))
(P/'nature-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False))
