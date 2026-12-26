#!/usr/bin/env python3
"""Readback native D and C/L patches; verify masks, coastline, atlas, hubs, compact comparison plots."""
import sys,json,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import colors,font_manager
from matplotlib.patches import Patch
S,HUB,O,Wk=map(Path,sys.argv[1:5]);H,W=1500,3000;CH,CW=300,600;R=1250
sha=lambda a:hashlib.sha256(a.tobytes()).hexdigest();fh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
w=np.load(S/'elevation-candidate.npz');C=w['height_m'].copy();old=w['landmask'].copy();p=np.load(S/'island-patch.npz');y0,y1,x0,x1=p['crop'];C[y0:y1,x0:x1]=p['height_m'];old[y0:y1,x0:x1]=p['landmask']
p=np.load(S/'terrain-C-patch.npz');C[p['rows'],p['cols']]=p['height_m'];L=C.copy();p=np.load(S/'L-from-C-height-patch.npz');L.ravel()[p['cell_id']]=p['height_m']
t=np.load(S/'combined-land-topology.npz');land=t['landmask'];sea=t['largest_ocean_4near'];atlas=np.load(S/'territorial-allocation-W108.npz')
D=L.copy();p=np.load(O/'D-from-L-height-patch.npz');assert len(np.unique(p['cell_id']))==len(p['cell_id']);D.ravel()[p['cell_id']]=p['height_m']
DD=C.copy();p=np.load(O/'D-from-C-height-patch.npz');assert len(np.unique(p['cell_id']))==len(p['cell_id']);DD.ravel()[p['cell_id']]=p['height_m'];assert np.array_equal(D,DD)
raw=np.fromfile(Wk/'D-height_m.bin',dtype='<i2').reshape(H,W);assert np.array_equal(raw,D)
j=json.load(open(O/'terrain-review.json'));assert all(sha(v)==j['native_height_hashes'][k] for k,v in [('C',C),('L',L),('D',D)])
assert sha(land)==j['land_mask_sha256'] and sha(sea)==j['ocean_mask_sha256']
assert np.array_equal(atlas['physical_land_candidate'],land) and fh(S/'territorial-allocation-W108.npz')==j['atlas_sha256']
m=D!=L;assert (m&~land).sum()==0 and (m&old).sum()==0 and (D[land]>0).all() and (D[sea]<0).all() and (D[~(land|sea)]==-32768).all()
hh=np.array([h['cell_id'] for h in json.load(open(HUB))]);assert len(hh)==397 and np.array_equal(D.ravel()[hh],L.ravel()[hh])
# 4-neighbor native coast cells, count only the D affected edge; compare native center elevation no sea datum change.
coast=land&(np.roll(sea,1,1)|np.roll(sea,-1,1)|np.vstack([np.zeros((1,W),bool),sea[:-1]])|np.vstack([sea[1:],np.zeros((1,W),bool)]))
coastchange=coast&m
q=lambda a:[float(np.min(a)),float(np.median(a)),float(np.percentile(a,95)),float(np.max(a))] if a.size else []
codes,cnt=np.unique(atlas['territorial_index_candidate'][m],return_counts=True)
assert j['transects']['Hajar']['changed_points']==0
v={'status':'independent native read-back and topology consistency, not final DEM/roads/drainage/climate','tests':{'C_to_D_and_L_to_D_replay_equal':True,'raw_height_file_equal':True,'archive_hash_match':True,'unchanged_land_ocean_masks':True,'new_relief_only_restored_land':True,'height_sign_all_land_ocean_unknown_water':True,'unmodified_existing_land':True,'all_397_centers_and_heights_unmodified':True,'W108_atlas_same_physical_land_and_byte_hash':True,'Hajar_exact_fixed_transect':True},'changed_territorial_codes_and_cell_counts':dict(zip(map(str,codes.tolist()),cnt.tolist())),'coastal_adjacency_changed_cells':int(coastchange.sum()),'coastal_adjacent_L_height_m_min_median_p95_max':q(L[coastchange]),'coastal_adjacent_D_height_m_min_median_p95_max':q(D[coastchange]),'all_other_masked_terrain_equal':True}
(O/'validation.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n');print(v)
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
# Focus on D footprint plus nearby Hajar transect range and all unchanged sea, show coarse terrain aggregation separate.
ys,xs=np.where(m);allp=[p for g in j['transects'].values() for p in g['samples']]
y0=min(ys.min(),min(p['native_row'] for p in allp))-10;y1=max(ys.max(),max(p['native_row'] for p in allp))+11
x0=min(xs.min(),min(p['native_col'] for p in allp))-13;x1=max(xs.max(),max(p['native_col'] for p in allp))+14
crop=np.s_[y0:y1,x0:x1];fig,ax=plt.subplots(1,3,figsize=(15,8),facecolor='#f6f4ed',constrained_layout=True)
cm=plt.cm.terrain.copy();cm.set_bad('#a9d5e5')
for a,k,label in [(ax[0],L,'W109 L（南部山地が不足）'),(ax[1],D,'WORLD111 D｜新地形候補')]:
 im=a.imshow(np.ma.masked_where(~land[crop],k[crop]),interpolation='nearest',cmap=cm,vmin=0,vmax=1450);a.set_title(label);a.set_axis_off()
fig.colorbar(im,ax=ax[:2],shrink=.65,orientation='horizontal',label='陸セル標高 m')
a=ax[2];delta=D[crop].astype('i4')-L[crop].astype('i4');a.imshow(np.ma.masked_where(~land[crop],delta),interpolation='nearest',cmap=cm,vmin=0,vmax=1450);a.set_title('変更量 D−L（同じ陸海形状）');a.set_axis_off()
for a in ax:
 a.contour(m[crop],levels=[.5],colors='#dd5e2b',linewidths=.7)
 for name,g in j['transects'].items():
  px=[p['native_col']-x0 for p in g['samples']];py=[p['native_row']-y0 for p in g['samples']];a.plot(px,py,color='#561b38',lw=1.5);a.annotate(name,(px[-1],py[-1]),xytext=(4,-3),textcoords='offset points',fontsize=10,bbox=dict(fc='white',alpha=.88,ec='none',pad=2))
fig.suptitle('LIVS｜WORLD111 ドファール参考・沿岸崖と内陸高原候補',fontsize=18,fontweight='bold')
fig.savefig(O/'LIVS-WORLD111-dhofar-map.png',dpi=130);plt.close(fig)
fig,axs=plt.subplots(2,1,figsize=(13,9),facecolor='#f6f4ed',constrained_layout=True)
for a,(name,g) in zip(axs,j['transects'].items()):
 s=g['samples'];x=np.array([p['distance_along_km'] for p in s]);l=np.array([p['L_height_m'] if p['medium']=='land' else np.nan for p in s]);d=np.array([p['D_height_m'] if p['medium']=='land' else np.nan for p in s]);hl=np.array([p['L_coarse_mean_land_m'] if p['medium']=='land' else np.nan for p in s]);hd=np.array([p['D_coarse_mean_land_m'] if p['medium']=='land' else np.nan for p in s])
 a.plot(x,l,color='#6f7c86',lw=2,label='L 旧陸高');a.plot(x,d,color='#80512e',lw=2,marker='.',ms=4,label='D 陸セル高');a.fill_between(x,0,np.nan_to_num(d),where=np.isfinite(d),color='#bec9a7',alpha=.5);a.plot(x,hl,color='#6f7c86',lw=1,ls='--',label='L 粗格子平均陸高');a.plot(x,hd,color='#d37e2f',lw=1.7,ls='--',label='D 粗格子平均陸高')
 for k in range(len(s)-1):
  if s[k]['medium']=='ocean':a.axvspan(x[k],x[k+1],color='#a5d2e8',alpha=.35,ec='none')
 a.set_xlim(0,x[-1]);a.set_ylim(0,1150);a.set_ylabel('標高 m');a.set_xlabel('固定断面距離（LIVS km）');a.set_title(f'{name}｜陸最高 L {g["L_native_max_land_m"]}m → D {g["D_native_max_land_m"]}m');a.legend(ncol=2,fontsize=9)
fig.suptitle('LIVS｜WORLD111  WORLD110固定断面に地形候補Dを適用',fontsize=18,fontweight='bold')
fig.savefig(O/'LIVS-WORLD111-dhofar-transects.png',dpi=130);plt.close(fig)
from PIL import Image
for p in O.glob('*.png'):Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
