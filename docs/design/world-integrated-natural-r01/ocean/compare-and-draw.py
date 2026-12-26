#!/usr/bin/env python3
import argparse,json,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--new-tag',default='L',choices=['new','L']);a=p.parse_args()
s=a.source;o=a.out;w=a.work
old=np.load(w/'old-ocean-current-candidate.npz');new=np.load(w/(a.new_tag+'-ocean-current-candidate.npz'))
oldr=json.loads((o/'old-review.json').read_text());newr=json.loads((o/(a.new_tag+'-review.json')).read_text());orig=json.loads((s/'ocean-review.json').read_text())
common=old['wet']&new['wet'];loss=old['wet']&~new['wet'];gain=new['wet']&~old['wet']
checks={}
for k in ['source_wind_hash','result_hash','native_ocean_cells','resolved_full_ocean_cells','active_vertices','sst_delta_min_max_C_by_season','max_flux_divergence','paired_advective_heat_residual_max','four_seasons_linear_residual']:
 checks[k]=orig[k]==oldr[k]
assert all(checks.values()),checks
assert int(common.sum())+int(gain.sum())==newr['resolved_full_ocean_cells']
assert int(common.sum())+int(loss.sum())==oldr['resolved_full_ocean_cells']
d=new['sst_delta']-old['sst_delta'];oa=new['ocean_air_adjustment']-old['ocean_air_adjustment'];la=new['land_air_adjustment']-old['land_air_adjustment']
def metric(x,mask=None):
 if mask is not None:x=x[:,mask]
 return {'rms':[float(np.sqrt(np.mean(v**2))) for v in x],'max_abs':[float(np.max(np.abs(v))) for v in x],'mean_abs':[float(np.mean(np.abs(v))) for v in x]}
result={'old_W54_saved_exact_replay':checks,'resolved_coarse_cell_overlap':int(common.sum()),'lost_resolved_coarse_cells':int(loss.sum()),'gained_resolved_coarse_cells':int(gain.sum()),'common_wet_sst_delta_difference_C':metric(d,common),'new_minus_old_ocean_air_adjustment_C':metric(oa),'new_minus_old_land_air_adjustment_C':metric(la),'scope':'W51 raw old W54 exact versus W51+W71+C with optional L new. Includes W71 changes. Shared wet cells only for SST diff. Full global array for atmosphere adjustment comparison. No absolute current velocity, deep ocean or real climate assessment.'}
(o/'old-new-comparison.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
# Model-native equal-area grid projected to equirectangular for explanatory figure.
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
top=np.load(s/'combined-land-topology.npz');land=top['landmask'];ocean=top['largest_ocean_4near']
H,W=300,600; ny,nx=540,1080
lat=90-(np.arange(ny)+.5)*180/ny;lon=-180+(np.arange(nx)+.5)*360/nx
ix=np.clip(((1-np.sin(np.radians(lat)))*H/2).astype(int),0,H-1);jx=((lon+180)*W/360).astype(int)
iyf=np.clip(((1-np.sin(np.radians(lat)))*1500/2).astype(int),0,1499);jxf=((lon+180)*3000/360).astype(int)
m=land[np.ix_(iyf,jxf)];sea=ocean[np.ix_(iyf,jxf)];ww=new['wet'][np.ix_(ix,jx)]
fig,axs=plt.subplots(2,2,figsize=(15,8.6),facecolor='#f6f3ec');fig.subplots_adjust(left=.035,right=.98,bottom=.10,top=.84,hspace=.25,wspace=.10)
fig.suptitle('LIVS WORLD109  |  表層循環・水温の再計算',x=.035,y=.96,ha='left',fontsize=24,fontweight='bold',color='#173f4a')
fig.text(.035,.90,'W51旧版の数値・ハッシュを完全再現 → W71＋C＋L地形・海岸で再計算。海流・水温は診断モデル、航行や実流速ではない。',fontsize=12,color='#365867')
def base(ax):
 rgb=np.full((ny,nx,3),[.83,.85,.84]);rgb[m]=[.89,.86,.78];rgb[ww&sea]=[.78,.88,.92];rgb[~m&~sea]=[.57,.69,.72]
 ax.imshow(rgb,extent=[-180,180,-90,90]);ax.contour(lon,lat,m.astype(float),levels=[.5],colors='#334c56',linewidths=.28);ax.set_xticks([]);ax.set_yticks([])
def vec(ax,j,title):
 base(ax);x,y=np.meshgrid(np.arange(-174,180,12),np.arange(-70,75,10));i=np.clip(((1-np.sin(np.radians(y)))*H/2).astype(int),0,H-1);k=((x+180)*W/360).astype(int)
 u=new['u'][j,i,k];v=new['v'][j,i,k];mask=new['wet'][i,k]&(np.hypot(u,v)>.004)
 ax.quiver(x[mask],y[mask],u[mask],v[mask],color='#24536e',scale=4.0,width=.0025)
 ax.set_title(title,loc='left',fontsize=13,color='#173f4a')
vec(axs[0,0],1,'北半球夏｜新候補の閉じた表層循環')
vec(axs[0,1],3,'北半球冬｜新候補の閉じた表層循環')
cmap=colors.LinearSegmentedColormap.from_list('diff',['#31598f','#f6f3e7','#b94c38']);cmap.set_bad(alpha=0)
def diff(ax,data,mask,lim,title):
 base(ax);view=np.where(mask,data,np.nan)[np.ix_(ix,jx)];im=ax.imshow(view,extent=[-180,180,-90,90],cmap=cmap,norm=colors.Normalize(-lim,lim),interpolation='nearest')
 ax.contour(lon,lat,m.astype(float),levels=[.5],colors='#334c56',linewidths=.28);ax.set_title(title,loc='left',fontsize=13,color='#173f4a');fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.047,pad=.04,extend='both').set_label('°C')
diff(axs[1,0],new['sst_delta'].mean(0),new['wet'],.5,'新候補｜海流あり－なし（4季平均）')
lim=max(.02,float(np.quantile(np.abs(d.mean(0)[common]),.99)))
diff(axs[1,1],d.mean(0),common,lim,'共通の解像海域｜新－旧の熱影響差')
fig.text(.035,.035,f'完全水面セル {oldr["resolved_full_ocean_cells"]:,} → {newr["resolved_full_ocean_cells"]:,}　｜　海岸・混合セル・狭い海峡・極域は未解像。灰色は未解像または比較対象外。',fontsize=11,color='#365867')
fig.savefig(o/'LIVS-WORLD109-ocean.png',dpi=120,facecolor=fig.get_facecolor());plt.close(fig)
print(json.dumps(result,ensure_ascii=False))
# Preferred L vs intermediate C: exact same ocean topology; source heights and winds differ.
if a.new_tag=='L' and (w/'new-ocean-current-candidate.npz').exists():
 c=np.load(w/'new-ocean-current-candidate.npz')
 cmp={'L_height_matches_terrain_raw':None,'wet_mask_equal':bool(np.array_equal(c['wet'],new['wet'])),'vertex_mask_equal':bool(np.array_equal(c['vertex'],new['vertex'])),'C_L_field_differences':{}}
 for k in ['fx','fy','sst_delta','ocean_air_adjustment','land_air_adjustment']:
  dd=new[k]-c[k];cmp['C_L_field_differences'][k]={'array_equal':bool(np.array_equal(c[k],new[k])),'max_abs':float(np.max(np.abs(dd))),'rms':float(np.sqrt(np.mean(dd*dd)))}
 # The separate terrain raw file is optional for detached reproducibility.
 if (s/'L-z.bin').exists():
  z=np.fromfile(s/'L-z.bin',np.int16).reshape(1500,3000);cmp['L_height_matches_terrain_raw']=hashlib.sha256(z.tobytes()).hexdigest()==newr['source_height_hash'];assert cmp['L_height_matches_terrain_raw']
 (o/'C-L-comparison.json').write_text(json.dumps(cmp,indent=2)+'\n')
