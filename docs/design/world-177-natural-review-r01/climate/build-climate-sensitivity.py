#!/usr/bin/env python3
"""WORLD108 conditional new-land microclimate and ecological sensitivity. No coupled global climate rerun."""
import numpy as np,json,hashlib,sys
from pathlib import Path
from scipy.spatial import cKDTree
root=Path(sys.argv[1]);clim=Path(sys.argv[2]);reg=Path(sys.argv[3]);out=Path(sys.argv[4])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
pins={
 'elevation-candidate.npz':'d913d8003a2491993a097bf7131c7914bba59c059687cb978cafbe974f6ca216',
 'island-patch.npz':'aa4b2c3e8a6967e06139e740ae23f5d5af2e9193a887d7a5964f47d79f85dbd7',
 'terrain-C-patch.npz':'33e35f29566617e1c72c52fe651e5d97ae5142a6907aae771477ede96371257b',
 'combined-land-topology.npz':'8a46b0603b899697ac1f4e48b83f0a6be92f6c3e0047a31768e124e769d957c1',
 'territorial-allocation-candidate.npz':'7b9df712d46b3011a01306b5b686c1f2bfabd318afa4ff07875cea9253ca25bb',
 'climate-candidate.npz':'6457524096a189e78ea503d9dd65500eca423f006d12a47140f326f5598a2a5a'}
for n,h in pins.items():assert sha((clim if n=='climate-candidate.npz' else root)/n)==h,n
Z=np.load(root/'elevation-candidate.npz');C=np.load(clim/'climate-candidate.npz')
L=Z['landmask'];O=Z['oceanmask'];h=Z['height_m']; W=3000;H=1500;R=1250
agg=lambda a:a.reshape(300,5,600,5).mean((1,3),dtype=np.float64)
L0=agg(L);assert np.array_equal(L0,C['land_fraction'])
assert np.array_equal(agg(O),C['ocean_fraction'])
assert np.array_equal(agg(~(L|O)),C['inland_fraction'])
oldh=agg(np.where(L,h,0))/np.maximum(L0,1e-12)
T0=C['temperature'];P0=C['precip'];assert T0.shape==P0.shape==(4,300,600)
assert np.isfinite(T0).all() and np.isfinite(P0).all() and (P0>=0).all()
N=np.load(root/'combined-land-topology.npz');NL=N['landmask'];NO=N['largest_ocean_4near']
isl=np.load(root/'island-patch.npz');a,b,c,d=isl['crop']; EL=L.copy();EO=O.copy();EH=h.copy()
EL[a:b,c:d]=isl['landmask'];EO[a:b,c:d]=isl['oceanmask'];EH[a:b,c:d]=isl['height_m']
patch=np.load(root/'terrain-C-patch.npz');r=patch['rows'].astype(int);co=patch['cols'].astype(int)
EH[r,co]=patch['height_m'];nn=patch['new_land'];rr=r[nn];cc=co[nn];ids=rr*W+cc;hh=EH[rr,cc]
assert len(ids)==31755 and np.unique(ids).size==31755 and not EL[rr,cc].any() and NL[rr,cc].all() and (hh>0).all()
assert np.array_equal(np.sort(ids),np.flatnonzero(NL&~EL))
old_effective=Z['height_m'].copy();old_effective[a:b,c:d]=isl['height_m']; assert np.array_equal(EH[EL],old_effective[EL])
A=np.load(root/'territorial-allocation-candidate.npz');owner=A['territorial_index_candidate'][rr,cc]
region=np.zeros(len(ids),np.uint8);maps={}
for i,name in enumerate(['central','east-C2-hybrid','arabia'],1):
 f=reg/(name+'.npz');p=np.load(f);maps[name]=sha(f)
 if name=='east-C2-hybrid':
  y,x=np.where(p['added_land']);ri=p['rows'][y]*W+p['cols'][x]
 else:ri=p['rows'].astype(int)*W+p['cols'].astype(int)
 sel=np.isin(ids,ri);assert int(sel.sum())==len(ri) and not np.any(region[sel]);region[sel]=i
assert (region>0).all() and list(np.bincount(region)[1:])==[942,943,29870]
# source nearest W58 climate cells with >=50% land avoids pure ocean thermal reference.
lat=lambda n:np.degrees(np.arcsin(1-2*(np.arange(n)+.5)/n))
lon=lambda n:(np.arange(n)+.5)*360/n-180
def xyz(lo,la):
 p,q=np.radians(lo),np.radians(la);return np.stack((np.cos(p)*np.cos(q),np.sin(p)*np.cos(q),np.sin(q)),axis=-1)
sy,sx=np.where(L0>=.5)
Q=xyz(lon(600)[sx],lat(300)[sy]);target=xyz(lon(3000)[cc],lat(1500)[rr])
di,idx=cKDTree(Q).query(target,workers=2)
y=sy[idx];x=sx[idx];distance=2*R*np.arcsin(np.clip(di/2,0,1))
# Bound nearest reference geography. No unbounded extrapolation.
supported=distance<=150
rates=[.004,.006,.008]
temp=np.stack([T0[:,y,x]-k*(hh-oldh[y,x])[None,:] for k in rates])
P=P0[:,rr//5,cc//5] # fixed W58 atmospheric-column precipitation; not new local rainfall
warm_supported=supported & (temp.min(axis=(0,1))>3)
Te=temp[1]
# W62 root-water demand proxy and 6 cycles; use W64 fixed scenario depth/texture variants (not geology).
# No snow assumption safe only for warm_supported across all tested rates. No hydro overlay inference.
need=128*np.clip(.20+.055*np.maximum(Te+4,0),.10,2.6)*np.clip((Te+5)/10,.15,1)
grow=Te>5;gneed=np.where(grow,need,0).sum(0)
warm=Te.max(0);cold=Te.min(0)
def soil(cap,mult):
 liquid=P*mult;storage=np.zeros(len(ids));err=0
 for yr in range(6):
  ratio=[]
  for j in range(4):
   avail=storage+liquid[j];up=np.minimum(need[j],avail);rem=avail-up;ex=np.maximum(rem-cap,0);storage=rem-ex
   err=max(err,float(np.abs(avail-up-ex-storage).max()));ratio.append(up/np.maximum(need[j],.001))
 rat=np.stack(ratio);actual=np.where(grow,rat*need,0).sum(0)/np.maximum(gneed,.001);dry=(grow&(rat<.6)).sum(0)
 annual=liquid.sum(0);pmin=liquid.min(0)
 code=np.full(len(ids),5,np.uint8)
 coldforest=(warm>=10)&(warm<20)&(cold<-10)&(annual>=200);code[coldforest]=9
 temper=(warm>=10)&~coldforest
 code[temper&(annual>=1000)&(pmin>=85)&(actual>=.75)]=4
 code[temper&((annual<600)|((warm-cold>=25)&(annual<850)&(warm>=20))|(actual<.72))]=6
 code[temper&(annual<450)&(actual<.84)]=7;code[temper&(annual<250)]=8
 season=(warm>=20)&(cold>=10)&(annual>=450)&(dry>=1);code[season]=3
 trop=(cold>=18)&(warm>=20)
 code[trop&(annual>=1200)&(pmin>=120)&(actual>=.8)]=1
 code[trop&~((annual>=1200)&(pmin>=120)&(actual>=.8))&(annual>=450)]=2
 code[trop&(annual<450)]=7;code[trop&(annual<250)]=8
 code[warm<10]=10;code[warm<=0]=11
 code[~warm_supported]=0
 assert err<1e-8 and (actual>=-1e-12).all() and (actual<=1+1e-12).all()
 return code,actual,err
# W64 C6-E test root scenarios: same fraction and rock at fixed depths; independent precipitation stress x0.7,1,1.3
cap_shallow=.5*.12*(1-.15)*1000
cap_deep=1*.12*(1-.15)*1000
cases=[(cap,mult,*soil(cap,mult)) for cap in [cap_shallow,cap_deep] for mult in [.7,1,1.3]]
assert len(cases)==6
base=cases[4][2]
sensitivity=np.any(np.stack([v[2]!=base for v in cases]),axis=0)
def count(code,sel):return {str(i):int(n) for i,n in enumerate(np.bincount(code[sel],minlength=12)) if n}
def summary(sel):
 valid=sel&supported;ws=sel&warm_supported
 return {'cells':int(sel.sum()),'supported_cells':int(valid.sum()),'warm_ecology_test_cells':int(ws.sum()),'unknown_ecology_cells':int((sel&~warm_supported).sum()),'reference_distance_km_p50_p95_max':np.percentile(distance[sel],[50,95,100]).tolist(),'terrain_m_p50_p95_max':np.percentile(hh[sel],[50,95,100]).tolist(),'mean_seasonal_temp_C_4_6_8C_per_km':temp[:,:,valid].mean(2).tolist() if valid.any() else None,'temp6_minmax_C_by_season':np.stack([Te[:,valid].min(1),Te[:,valid].max(1)]).T.tolist() if valid.any() else None,'frozen_W58_column_precip_mean_mm_seasons':P[:,sel].mean(1).tolist(),'frozen_W58_column_annual_mm_p50_p95':np.percentile(P[:,sel].sum(0),[50,95]).tolist(),'six_cases':[{'capacity_mm':v[0],'precip_stress_multiplier':v[1],'conditional_category_counts':count(v[2],sel),'mean_water_satisfaction':float(v[3][ws].mean()) if ws.any() else None,'max_balance_residual_mm':v[4]} for v in cases],'category_sensitive_cells':int((ws&sensitivity).sum())}
# 17 original climate screens geometry/revisit diagnostic. Baseline on W58 L>=0.5; old reference is fixed, no updated pass claim.
probes=[('C1-S',82,21,45),('C1-P',82,38,40),('C1-I',131.4,34.5181,32),('C1-N',100,61,45),('C2-M',20.52,51.26,45),('C2-S',22,38,32),('C3-T',7.8,6.51,55),('C3-D',8,24,50),('C3-S',20,-24,45),('C4-P',-100,43,60),('C4-W',-118,49,45),('C5-T',-56.64,-10.99,55),('C5-S',-63,-38,45),('C6-D',82,-27,45),('C6-E',102,-26,35),('C7-I',-6,-85.815,40),('C7-C',60,-63,30)]
Lnew=agg(NL);Onew=agg(NO);Jnew=1-Lnew-Onew
assert np.allclose(Jnew,agg(~(NL|NO)))
changed=(Lnew!=L0)|(Onew!=C['ocean_fraction'])|(np.abs(Jnew-C['inland_fraction'])>1e-12)
Y,X=np.meshgrid(lat(300),lon(600),indexing='ij')
G=xyz(X,Y)
screens=[]
for n,lo,la,rad in probes:
 q=xyz(np.array(lo),np.array(la));select=2*R*np.arcsin(np.clip(np.linalg.norm(G-q,axis=-1)/2,0,1))<=rad
 newinside=2*R*np.arcsin(np.clip(np.linalg.norm(target-q,axis=-1)/2,0,1))<=rad
 screens.append({'id':n,'radius_km':rad,'coarse_changed_fraction_cells_in_radius':int((select&changed).sum()),'new_land_native_cells_within_radius':int(newinside.sum()),'old_land_majority_samples':int((select&(L0>=.5)).sum()),'new_land_majority_samples':int((select&(Lnew>=.5)).sum()),'coupled_validation_required':True})
out.mkdir(exist_ok=True)
report={'status':'Fixed-atmosphere temperature and hypothetical root-zone sensitivity only; not actual coupled climate/hydrology/soil or accepted biome. New precipitation not calculated.','fixed_source_sha256':pins,'region_patch_hashes':maps,'coarse_grid':[300,600],'new_native_land_cells':int(len(ids)),'coarse_domain_fraction_changed_cells':int(changed.sum()),'coarse_new_land_changed_cells':int((Lnew!=agg(EL)).sum()),'thermal_reference_land_fraction_min':.5,'thermal_distance_cutoff_km':150,'lapse_C_per_km':[4,6,8],'precipitation':'W58 same coarse atmospheric column only, frozen despite old land/ocean change; not local new-land prediction. 0.7/1.3 are hypothetical sensitivity, not inferred climate probabilities.','water':'W62 bucket demand/classification and W64 C6-E root-depth test parameters (0.5/1.0m, 0.12 fine-earth water, 0.15 stones), no geological material assignment; no frozen water model; require all tested seasonal temperatures >3C to classify hypothetically. Code 0 means unknown, not ocean.','new_land_total':summary(np.ones(len(ids),bool)),'region_summaries':{n:summary(region==i) for i,n in enumerate(['central','east_mediterranean','arabia'],1)},'pending_regions':{n:summary(owner==i) for n,i in [('ARE',260),('QAT',261),('KWT',262),('OMN',264),('PSX',255)] if (owner==i).any()},'representative_17_revisit':screens}
# PSX temporary code exact from ledger: ascertain by source, passed separately if different.
np.savez_compressed(out/'climate-ecology-sensitivity.npz',rows=rr.astype(np.int16),cols=cc.astype(np.int16),region=region,owner_pending_or_existing=owner,height_m=hh,reference_rows=y.astype(np.int16),reference_cols=x.astype(np.int16),reference_distance_km=distance.astype(np.float32),supported=supported,warm_supported=warm_supported,temperature_C_by_lapse=temp.astype(np.float32),frozen_W58_precip_mm=P.astype(np.float32),soil_case_codes=np.stack([v[2] for v in cases]),soil_case_water_satisfaction=np.where(warm_supported,np.stack([v[3] for v in cases]),np.nan).astype(np.float32))
report['output_npz_sha256']=sha(out/'climate-ecology-sensitivity.npz')
(out/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'total':report['new_land_total'],'region':report['region_summaries'],'pending':report['pending_regions'],'changed_coarse':report['coarse_domain_fraction_changed_cells'],'screens':screens},ensure_ascii=False))

