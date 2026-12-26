#!/usr/bin/env python3
"""Compare matched whole-world zero orographic condensation with W109 L; retain actual full control locally."""
import numpy as np,json,sys,hashlib
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
from matplotlib.patches import Patch
S=Path(sys.argv[1]);B=Path(sys.argv[2]);Z=Path(sys.argv[3]);O=Path(sys.argv[4]);runner=Path(sys.argv[5]);ocean_input=Path(sys.argv[6])
H,W=1500,3000;CH,CW=300,600;R=1250.
sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest();fh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=np.load(B/'climate-candidate.npz');z=np.load(Z/'climate-candidate.npz')
review0=json.load(open(Z/'review.json'));review1=json.load(open(S/'L-review.json'))
assert review0['controls']=={'diffusion':.035,'monsoon_scale':1.,'oro_scale':0.,'ocean_evap_scale':1.}
assert review0['native_height_sha256']==review1['native_height_sha256']
assert fh(B/'climate-candidate.npz')==review1['output_sha256'] and fh(Z/'climate-candidate.npz')==review0['output_sha256']
same=['temperature','land_temperature','sea_temperature','wind_e','wind_n','land_fraction','ocean_fraction','inland_fraction','ocean_E']
frozen={}
for k in same:
 a=b[k];c=z[k];assert np.array_equal(a,c),k;frozen[k]={'sha256':sha(a),'shape':list(a.shape),'array_equal':True}
for k in ['elevation-candidate.npz','island-patch.npz','combined-land-topology.npz','terrain-C-patch.npz','territorial-allocation-candidate.npz','preferred_height_input','old_W58']:
 assert review0['source_hashes'][k]==review1['source_hashes'][k],k
# W109 climate reconstructed boundary NPZ carries its three consumed arrays only.
# Container-byte identity differs; independent decoded hashes fixed in W109 ocean archive.
ocean_ref={'ocean_air_adjustment':'f95ae82eecace439129ee1dfe2db691ef6591eb95834ef6850d798544a3ea56d','land_air_adjustment':'00cbabd33771481bb04b4a6bcbc1807f9a598fd3039330986fbc5608050a2e2d','ocean_fraction':'8678de94f2a73b622cc6f4843058f0015251156143351a72e8e60187605a7289'}
oc=np.load(ocean_input);assert all(sha(oc[k])==v for k,v in ocean_ref.items())
assert fh(ocean_input)==review0['source_hashes']['current_ocean_candidate']
ocean_prov={'W109_original_container_sha256':review1['source_hashes']['current_ocean_candidate'],'W110_reconstructed_container_sha256':fh(ocean_input),'container_byte_identity':fh(ocean_input)==review1['source_hashes']['current_ocean_candidate'],'consumed_array_sha256_verified':ocean_ref}
assert review0['proposed_corridors']==review1['proposed_corridors']
height=np.load(S/'elevation-candidate.npz')['height_m'].copy()
p=np.load(S/'island-patch.npz');a,d,c,e=p['crop'];height[a:d,c:e]=p['height_m']
p=np.load(S/'terrain-C-patch.npz');height[p['rows'],p['cols']]=p['height_m']
p=np.load(S/'L-from-C-height-patch.npz');height.ravel()[p['cell_id']]=p['height_m']
t=np.load(S/'combined-land-topology.npz');L=t['landmask'];o=t['largest_ocean_4near'];assert sha(height)==review0['native_height_sha256']
l=b['land_fraction'];h=np.where(L,height,0).reshape(CH,5,CW,5).mean((1,3))/np.maximum(l,1e-12)
u=b['wind_e'];v=b['wind_n'];oro=[]
for j in range(4):
 wz=np.where(u[j]>=0,np.roll(h,1,1),np.roll(h,-1,1));nz=np.vstack([h[:1],h[:-1]]);sz=np.vstack([h[1:],h[-1:]])
 vz=np.where(v[j]>=0,sz,nz);uplift=np.maximum(0,h-wz)*np.abs(u[j])+np.maximum(0,h-vz)*np.abs(v[j]);oro.append(np.clip(uplift/18000,0,.13)*l)
oro=np.stack(oro);P=b['precip'];P0=z['precip'];delta=P-P0;land_area=float(l.sum())
ann=lambda a:a.sum(0)
q=lambda a:[float(np.min(a)),float(np.median(a)),float(np.percentile(a,95)),float(np.max(a))]
area=lambda p:float(np.sum(p*l)/land_area)
glob={'global_area_weighted_land_annual_precip_mm':{'baseline':area(ann(P)),'oro_zero':area(ann(P0)),'baseline_minus_zero':area(ann(delta))},'land_coarse_rain_increase_cells_when_oro_removed':int(np.sum((l>0)&(ann(delta)<-1e-8))),'land_coarse_rain_decrease_cells_when_oro_removed':int(np.sum((l>0)&(ann(delta)>1e-8))),'annual_delta_mm_all_land_cells_min_median_p95_max':q(ann(delta)[l>0]),'retained_global_region_pass':{'baseline':review1['new_region_pass'],'zero':review0['new_region_pass']},'retained_global_contrast_pass':{'baseline':review1['new_contrast_pass'],'zero':review0['new_contrast_pass']},'zero_region_fail_ids':[r['id'] for r in review0['new_regions'] if not r['passed']],'zero_contrast_fail_names':[r['name'] for r in review0['new_contrasts'] if not r['passed']],'all_mass_checks_passed':len(review0['mass_checks'])==12,'zero_mass_residual_max':{k:review0[k] for k in ['maximum_atmosphere_residual_mm_cell','maximum_land_residual_mm_cell','maximum_precip_partition_residual_mm_cell']}}
assert glob['all_mass_checks_passed'] and max(glob['zero_mass_residual_max'].values())<1e-6
owner=np.load(S/'territorial-allocation-candidate.npz')['territorial_index_candidate'];country={}
for name,code in [('OMN',264),('ARE',260),('KWT',262),('QAT',261),('PSX',255)]:
 y,x=np.where(owner==code);ry,rx=y//5,x//5;assert L[y,x].all()
 country[name]={'native_cells':len(y),'coarse_cells':len(set(zip(ry,rx))),'baseline_annual_mm':float(ann(P)[ry,rx].mean()),'zero_annual_mm':float(ann(P0)[ry,rx].mean()),'effect_mm':float(ann(delta)[ry,rx].mean()),'baseline_season_mean_mm':P[:,ry,rx].mean(1).tolist(),'zero_season_mean_mm':P0[:,ry,rx].mean(1).tolist(),'baseline_orographic_loss_term_mean':oro[:,ry,rx].mean(1).tolist(),'height_m_min_median_p95_max':q(height[y,x]),'baseline_runoff_model_mm_annual':float(b['runoff_land_mm'][ry,rx].mean()),'zero_runoff_model_mm_annual':float(z['runoff_land_mm'][ry,rx].mean())}
geog=json.load(open(O/'transect-geometry.json'));tran={};rows=[]
for name,g in geog['groups'].items():
 ss=g['samples'];ry=np.array([p['coarse_row'] for p in ss]);rx=np.array([p['coarse_col'] for p in ss]);geo=np.array([p['medium']=='land' for p in ss])
 for i,p in enumerate(ss):
  p.update({'baseline_precip_season_mm':P[:,ry[i],rx[i]].tolist(),'zero_precip_season_mm':P0[:,ry[i],rx[i]].tolist(),'oro_loss_term_season':oro[:,ry[i],rx[i]].tolist(),'wind_e_season':u[:,ry[i],rx[i]].tolist(),'wind_n_season':v[:,ry[i],rx[i]].tolist()})
 # Independent coarse counts (not pseudo-independent native measurements).
 if geo.any():
  unique=np.unique(ry[geo]*CW+rx[geo]);yy,xx=np.divmod(unique,CW)
  tr={'n_native':len(ry),'n_native_land':int(geo.sum()),'n_distinct_land_climate_blocks':len(unique),'native_max_land_m':max(p['height_m'] for p in ss if p['medium']=='land'),'baseline_mean_annual_mm_distinct_land_blocks':float(ann(P)[yy,xx].mean()),'zero_mean_annual_mm_distinct_land_blocks':float(ann(P0)[yy,xx].mean()),'mean_effect_mm_distinct_land_blocks':float(ann(delta)[yy,xx].mean()),'max_oro_term_actual':float(oro[:,yy,xx].max()),'native_land_ocean_center_max_km':max(p['ocean_center_distance_km'] for p in ss if p['medium']=='land'),'native_land_adjacent_grade_max_pct':max(p['adjacent_native_land_grade_max_pct'] or 0 for p in ss if p['medium']=='land')}
 else:tr={}
 tran[name]=dict(**tr,samples=ss)
# Compact actual coarse arrays in specified broad Arabian + Mediterranean study rectangle, no synthetic blending.
lon=(np.arange(CW)+.5)*360/CW-180;lat=np.degrees(np.arcsin(1-2*(np.arange(CH)+.5)/CH))
yy,xx=np.where((lon[None,:]>10)&(lon[None,:]<65)&(lat[:,None]>0)&(lat[:,None]<45))
np.savez_compressed(O/'regional-orography-diagnostic.npz',coarse_row=yy.astype('i2'),coarse_col=xx.astype('i2'),land_fraction=l[yy,xx],height_land_mean_m=h[yy,xx],baseline_precip_mm=P[:,yy,xx],zero_oro_precip_mm=P0[:,yy,xx],baseline_orographic_loss=oro[:,yy,xx],baseline_runoff=b['runoff'][:,yy,xx],zero_runoff=z['runoff'][:,yy,xx])
doc={'status':'all-year global parameter ablation, not an estimate of actual physical precipitation contribution; feedback and downstream redistribution included','revision':'aa8ecba2129afb25c3882a1d97a33017a1e7f6af','runner_sha256':fh(runner),'baseline_climate_sha256':fh(B/'climate-candidate.npz'),'zero_climate_sha256':fh(Z/'climate-candidate.npz'),'zero_decoded_field_sha256':{k:sha(z[k]) for k in z.files},'exact_frozen_fields':frozen,'geometry_height_matched':True,'source_inputs_match_byte_or_verified_consumed_array':True,'ocean_boundary_input_provenance':ocean_prov,'global':glob,'countries':country,'transects':tran,'regional_npz_sha256':fh(O/'regional-orography-diagnostic.npz')}
(O/'review.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'global':glob,'countries':country,'transects':{k:{kk:vv for kk,vv in v.items() if kk!='samples'} for k,v in tran.items()}},ensure_ascii=False,indent=2))
# Visual geography transects: underlying physical land and ocean, height on top, 4-season rainfall comparison.
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(2,2,figsize=(15,9),facecolor='#f7f3ea',constrained_layout=True)
for i,(name,tr) in enumerate(tran.items()):
 s=tr['samples'];x=np.array([p['distance_along_km'] for p in s]);zland=np.array([p['height_m'] if p['medium']=='land' else np.nan for p in s]);y0=np.array([p['height_m'] if p['medium']=='ocean' else np.nan for p in s]);p=np.array([p['baseline_precip_season_mm'] for p in s]);p0=np.array([p['zero_precip_season_mm'] for p in s]);hco=np.array([p['climate_block_mean_land_height_m'] if p['medium']=='land' else np.nan for p in s])
 a=axs[i,0];a.plot(x,zland,color='#805631',lw=2,label='実L陸セル標高');a.plot(x,hco,color='#cc7122',lw=1.7,ls='--',label='粗格子平均陸標高');a.fill_between(x,0,np.nan_to_num(zland),where=np.isfinite(zland),color='#a9b981',alpha=.65);a.axhline(0,color='#2b7f9a');a.set_ylabel('標高（m）');a.set_xlabel('LIVS断面距離 km');a.set_title(f'{name}｜地形（海を挟む点は空白）');a.legend(fontsize=9);a.set_xlim(x[0],x[-1])
 for k in range(len(s)-1):
  if s[k]['medium']=='ocean':a.axvspan(x[k],x[k+1],fc='#9acee8',alpha=.25,ec='none')
 if name=='Dhofar':a.set_ylim(0,1100);a.text(.03,.93,'南側山地：この断面最大64m',transform=a.transAxes,va='top',color='#6b3525',fontsize=11,bbox=dict(fc='white',alpha=.92,ec='none'))
 b1=axs[i,1];b1.plot(x,p.sum(1),color='#144e6a',label='W109 L',lw=2);b1.plot(x,p0.sum(1),color='#d66f39',label='W110 地形性凝結ゼロ',lw=2);b1.plot(x,p[:,1],color='#144e6a',lw=1,ls='--',label='夏季 W109');b1.plot(x,p0[:,1],color='#d66f39',lw=1,ls='--',label='夏季 ゼロ')
 for k in range(len(s)-1):
  if s[k]['medium']=='ocean':b1.axvspan(x[k],x[k+1],fc='#9acee8',alpha=.25,ec='none')
 b1.set_xlabel('LIVS断面距離 km');b1.set_ylabel('モデル降水 mm/年・季');b1.set_title(f'{name}｜降水比較（約10kmの計算格子）');b1.legend(fontsize=9);b1.set_xlim(x[0],x[-1])
fig.suptitle('LIVS｜WORLD110 地形性凝結だけを無効にした全世界比較',fontsize=19,fontweight='bold')
fig.savefig(O/'LIVS-WORLD110-orography-transects.png',dpi=130);plt.close(fig)
# Arabia regional effect maps; zero is intervention, positive original-minus-zero and negative redistribution
coastmask=l>0;d=ann(delta);rows=np.flatnonzero((lat>0)&(lat<45));cols=np.flatnonzero((lon>10)&(lon<65));r0,r1=rows.min(),rows.max()+1;c0,c1=cols.min(),cols.max()+1;crop=np.s_[r0:r1,c0:c1]
fig,axs=plt.subplots(1,3,figsize=(16,8),facecolor='#f7f3ea',constrained_layout=True)
vmax=float(max(500,np.percentile(np.r_[ann(P)[crop].ravel(),ann(P0)[crop].ravel()],95)))
for a,k,title in [(axs[0],ann(P),'W109 L'),(axs[1],ann(P0),'地形性凝結ゼロ')]:
 im=a.imshow(k[crop],vmin=0,vmax=vmax,cmap='YlGnBu',interpolation='nearest');a.contour(coastmask[crop],levels=[.5],colors='#545650',linewidths=.55);a.set_title(title,fontsize=14);a.set_axis_off()
fig.colorbar(im,ax=axs[:2],orientation='horizontal',shrink=.6,label='モデル年降水 mm')
a=axs[2];vmax=max(50,float(np.percentile(np.abs(d[crop]),98)));im=a.imshow(d[crop],cmap='RdBu_r',norm=colors.TwoSlopeNorm(vmin=-vmax,vcenter=0,vmax=vmax),interpolation='nearest');a.contour(coastmask[crop],levels=[.5],colors='#545650',linewidths=.55);a.set_title('W109−ゼロ（減少・再配分）',fontsize=14);a.set_axis_off();fig.colorbar(im,ax=a,orientation='horizontal',shrink=.8,label='差 mm')
for axis in axs:
 for name,tr in tran.items():
  s=tr['samples'];x=[p['coarse_col']-c0 for p in s];y=[p['coarse_row']-r0 for p in s];axis.plot(x,y,color='#541931',lw=1.2);axis.annotate(name,(x[-1],y[-1]),xytext=(3,3),textcoords='offset points',fontsize=8,bbox=dict(fc='white',alpha=.8,ec='none',pad=1))
fig.suptitle('LIVS｜WORLD110 地形性凝結の作用と降水再配分（地域抜粋）',fontsize=19,fontweight='bold')
fig.savefig(O/'LIVS-WORLD110-orography-regional.png',dpi=130);plt.close(fig)
from PIL import Image
for p in O.glob('*.png'):Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
