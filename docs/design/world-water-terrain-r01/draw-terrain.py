#!/usr/bin/env python3
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager, colors
from scipy import ndimage
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent
r=json.load(open(P/'local-terrain-review.json'));v=json.load(open(P/'terrain-comparison.json'));z=np.load(P/'elevation-candidate.npz');w=np.load(P/'routed/watershed-candidate.npz')
raw=np.load(D/'world-elevation-r01/elevation-candidate.npz')['height_m'];h=z['height_m'];H,W=h.shape;R=1250.
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
lab,n=ndimage.label((w['diagnostic_spill_m']>h)&z['landmask'])
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(14,10),facecolor='#f6f3ec')
fig.text(.045,.963,'LIVS  |  河谷・湖の局所地形比較 01',fontsize=25,weight='bold',color='#183f4a')
fig.text(.045,.927,'地形・流域の候補を比較  •  満水を仮定した形状であり、実際の湖水位ではない',fontsize=12,color='#526d73')
fig.text(.045,.881,'全掘削 804セル → 貯留保持 107セル　｜　47経路の源流・流出口を維持',fontsize=17,weight='bold',color='#35616b')
# Real route profile across C5 depression rather than an illustrative drawing.
q=next(x for x in v['profiles'] if x['id']=='C5-R02');p=np.array(q['path']);g=np.array(q['mixed_ground_m']);stage=np.array(q['conditional_stage_m']);c=np.array(q['all_carve_m']);mask=stage>g
# focus on the longest candidate depression section and nearby approaches
d=np.where(mask)[0];start=max(0,int(d.min())-8);end=min(len(p),int(d.max())+9)
x=lon[p%W];y=lat[p//W]
dl=np.radians(np.diff(x));dy=np.radians(np.diff(y));dxy=2*R*np.arcsin(np.sqrt(np.clip(np.sin(dy/2)**2+np.cos(np.radians(y[:-1]))*np.cos(np.radians(y[1:]))*np.sin(dl/2)**2,0,1)));xx=np.r_[0,np.cumsum(dxy)];xx-=xx[start]
a=fig.add_axes([.08,.575,.84,.235]);sl=slice(start,end)
a.fill_between(xx[sl],g[sl],stage[sl],where=mask[sl],color='#9cc8d4',alpha=.65,label='越流高までの潜在貯留（仮）')
a.plot(xx[sl],g[sl],color='#6a583a',lw=1.9,label='貯留保持案の地面（元地形）')
a.plot(xx[sl],c[sl],color='#bc7750',lw=1.5,ls='--',label='全掘削案の地面')
a.plot(xx[sl],stage[sl],color='#2b7695',lw=1.4,ls=':',label='条件付き流れの高さ')
a.set_title('C5-R02：低地を削り続ける代わりに、貯留できる形を残す',loc='left',fontsize=14,weight='bold',color='#183f4a')
a.set_ylabel('標高 m');a.set_xlabel('経路距離 km（この区間）');a.legend(loc='upper right',fontsize=9,frameon=False);a.grid(alpha=.2);a.spines[['right','top']].set_visible(False)
# Exactly recomputed depression footprints and depth to diagnostic spill.
dep=w['diagnostic_spill_m'].astype(int)-h.astype(int)
cmap=colors.LinearSegmentedColormap.from_list('depth',['#bce4db','#62b9c6','#347d9f','#224a76'])
for j,l in enumerate(r['new_rift']):
    patch=next(p for p in v['rift_patches'] if p['id']==l['id']);lo,la=patch['center_lon_lat'];m=lab==l['component'];idx=np.where(m)
    y0=max(0,int(idx[0].min())-8);y1=min(H,int(idx[0].max())+9);x0=max(0,int(idx[1].min())-8);x1=min(W,int(idx[1].max())+9)
    X=(lon[x0:x1]-lo)*np.pi/180*R*np.cos(np.radians(la));Y=(lat[y0:y1]-la)*np.pi/180*R
    ax=fig.add_axes([.07+j*.47,.155,.405,.31])
    ax.pcolormesh(X,Y,h[y0:y1,x0:x1],cmap='terrain',shading='nearest',alpha=.65)
    wm=np.where(m[y0:y1,x0:x1],dep[y0:y1,x0:x1],np.nan)
    im=ax.pcolormesh(X,Y,wm,cmap=cmap,vmin=0,vmax=90,shading='nearest')
    ax.contour(X,Y,m[y0:y1,x0:x1].astype(float),levels=[.5],colors='#234e70',linewidths=1)
    ax.contour(X,Y,h[y0:y1,x0:x1],levels=7,colors='#5f6a51',linewidths=.45,alpha=.6)
    ax.set_aspect('equal');ax.set_xlabel('東西 km');ax.set_ylabel('南北 km')
    ax.set_title(f"{l['id']}  潜在水面 {l['max_footprint_km2']:.0f} km²",loc='left',weight='bold',fontsize=14,color='#183f4a')
    ax.text(.02,.02,f"越流高 {l['spill_m']}m / 最大深さ {l['max_depth_to_spill_m']}m\n外部流入候補 {l['water_input']['annual_external_land_runoff_potential_km3']:.2f} km³/比較年",transform=ax.transAxes,va='bottom',fontsize=10,bbox={'fc':'#f6f3ec','ec':'none','alpha':.94})
    cb=fig.colorbar(im,ax=ax,fraction=.040,pad=.03);cb.set_label('越流高までの深さ m')
fig.text(.045,.083,'再計算：非極地47経路の元源流は同じ流出口へ。残る逆勾配227区間は全て貯留域内。',fontsize=12,color='#35616b',weight='bold')
fig.text(.045,.043,'青い湖の領域は地形から求めた最大湛水範囲。実際の季節水位・蒸発・地下水・流出は別途算定。',fontsize=11,color='#526d73')
p=P/'LIVS-WORLD-WATER-TERRAIN-01.png';fig.savefig(p,dpi=125,facecolor=fig.get_facecolor());plt.close(fig);Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)
