import numpy as np,json,sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import colors,font_manager
S=Path(sys.argv[1]);O=Path(sys.argv[2]);H,W=1500,3000
height=np.load(S/'elevation-candidate.npz')['height_m'].copy();p=np.load(S/'island-patch.npz');a,b,c,d=p['crop'];height[a:b,c:d]=p['height_m'];p=np.load(S/'terrain-C-patch.npz');height[p['rows'],p['cols']]=p['height_m'];p=np.load(S/'L-from-C-height-patch.npz');height.ravel()[p['cell_id']]=p['height_m'];t=np.load(S/'combined-land-topology.npz');L=t['landmask'];o=t['largest_ocean_4near']
j=json.load(open(O/'transect-geometry.json'));font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(14,8),facecolor='#f7f4ed',constrained_layout=True);gs=fig.add_gridspec(2,2,width_ratios=[1.1,1])
a=fig.add_subplot(gs[:,0]);allp=[v for g in j['groups'].values() for v in g['samples']];r0=min(p['native_row'] for p in allp)-18;r1=max(p['native_row'] for p in allp)+19;c0=min(p['native_col'] for p in allp)-20;c1=max(p['native_col'] for p in allp)+21
crop=np.s_[r0:r1,c0:c1];z=np.ma.masked_where(~L[crop],height[crop]);cm=plt.cm.terrain.copy();cm.set_bad('#91c5d9');im=a.imshow(z,interpolation='nearest',vmin=0,vmax=1600,cmap=cm);a.set_title('LIVSの地形候補L｜地理断面の位置');a.set_axis_off()
for name,g in j['groups'].items():
 s=g['samples'];y=np.array([v['native_row']-r0 for v in s]);x=np.array([v['native_col']-c0 for v in s]);a.plot(x,y,color='#a3303b',lw=2.0);a.scatter([x[0],x[-1]],[y[0],y[-1]],s=40,fc='#ffe4af',ec='#753227',zorder=10);a.annotate(name,(x[-1],y[-1]),xytext=(5,-5),textcoords='offset points',fontsize=13,color='#7d2840',bbox=dict(fc='white',alpha=.87,ec='none',pad=2))
fig.colorbar(im,ax=a,orientation='horizontal',shrink=.75,label='陸セル標高 m')
for i,(name,g) in enumerate(j['groups'].items()):
 a=fig.add_subplot(gs[i,1]);s=g['samples'];x=np.array([p['distance_along_km'] for p in s]);z=np.array([p['height_m'] if p['medium']=='land' else np.nan for p in s]);h=np.array([p['climate_block_mean_land_height_m'] if p['medium']=='land' else np.nan for p in s]);d=np.array([p['ocean_center_distance_km'] if p['medium']=='land' else 0 for p in s])
 for k in range(len(s)-1):
  if s[k]['medium']=='ocean':a.axvspan(x[k],x[k+1],color='#90c6de',alpha=.35,ec='none')
 a.plot(x,z,marker='.',ms=3,color='#77533c',lw=1.8,label='実L陸標高');a.plot(x,h,color='#d38645',ls='--',lw=1.7,label='粗格子平均標高');a.fill_between(x,0,np.nan_to_num(z),where=np.isfinite(z),color='#b8c397',alpha=.55)
 a.set_ylim(0,1150);a.set_ylabel('標高 m');a.set_xlabel('断面距離（LIVS km）');a.set_title(f'{name}｜陸最大{g["max_land_height_m"]}m・{g["n_land_points"]}/{g["n_native_points"]}点が陸地')
 a2=a.twinx();a2.plot(x,d,ls=':',color='#247d9b',lw=1.2,label='最寄り海のセル中心距離');a2.set_ylim(0,80);a2.set_ylabel('最寄り海 km',color='#247d9b')
 handles,labels=a.get_legend_handles_labels();handles2,labels2=a2.get_legend_handles_labels();a.legend(handles+handles2,labels+labels2,loc='upper left',fontsize=9)
fig.suptitle('LIVS｜WORLD110  気候結果を見る前に固定した海岸〜内陸断面',fontsize=18,fontweight='bold')
fig.savefig(O/'LIVS-WORLD110-geography-only.png',dpi=130)
from PIL import Image
p=O/'LIVS-WORLD110-geography-only.png';Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
