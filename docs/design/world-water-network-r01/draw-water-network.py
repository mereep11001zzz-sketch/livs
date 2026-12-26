#!/usr/bin/env python3
from pathlib import Path
import json, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patheffects import withStroke
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent
r=json.load(open(P/'water-network-review.json'))
z=np.load(D/'world-elevation-r01/elevation-candidate.npz');w=np.load(D/'world-watersheds-r01/watershed-candidate.npz');land=z['landmask'];sea=z['oceanmask'];lake=~(land|sea);H,W=land.shape
lat=np.degrees(np.arcsin(1-2*(np.arange(H)+.5)/H));lon=(np.arange(W)+.5)*360/W-180
def coords(p):p=np.array(p);return lon[p%W],lat[p//W]
ny,nx=900,1800;la=90-(np.arange(ny)+.5)*180/ny;lo=-180+(np.arange(nx)+.5)*360/nx
iy=np.clip(((1-np.sin(np.radians(la)))*H/2).astype(int),0,H-1);ix=((lo+180)*W/360).astype(int)
sel=np.ix_(iy,ix)
rgb=np.full((H,W,3),[219,234,238],np.uint8);rgb[land]=[238,231,208];rgb[lake]=[75,160,176]
# Visualize catchments of the selected representative routes; other terrain remains neutral.
for ch in r['channels']:
    if ch['continent_group']=='C7':color=[213,220,225]
    else:color=[190,219,220] if ch['outlet_id']%2 else [207,225,210]
    rgb[w['outlet_id']==ch['outlet_id']]=color
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(15,10.5),facecolor='#f6f3ec')
fig.text(.045,.965,'LIVS  |  河川・湖・水系の設計候補 01',fontsize=25,weight='bold',color='#183f4a')
fig.text(.045,.928,'地形から求めた流路に四季の水収支を接続  •  恒常河川・湖水位の確定ではない',fontsize=13,color='#526d73')
ax=fig.add_axes([.045,.39,.91,.515])
ax.imshow(rgb[sel],extent=[-180,180,-90,90],aspect='equal',interpolation='nearest')
# Raster minor drainage line only where upstream cells cover >= 8000 km².
# Exact source masks, paths from stored cell IDs; break plot at antimeridian.
def line(p,**kw):
    x,y=coords(p);split=np.where(np.abs(np.diff(x))>180)[0]+1
    for a,b in zip(np.split(x,split),np.split(y,split)):ax.plot(a,b,**kw)
for ch in r['channels']:
    polar=ch['continent_group']=='C7';color='#747f9e' if polar else '#236b91'
    line(ch['mainstem_cell_ids'],color=color,lw=1.35 if not polar else 1.1,linestyle='--' if polar else '-',zorder=4)
    x,y=ch['terminal_lon_lat'];ax.scatter(x,y,s=10,color=color,zorder=5,edgecolor='white',linewidth=.25)
    x,y=ch['source_lon_lat'];ax.scatter(x,y,s=8,marker='o',facecolor='#fff',edgecolor=color,linewidth=.7,zorder=5)
for l in r['inland_water']:
    if l['area_km2']>=70:
        x,y=l['center_lon_lat'];ax.scatter(x,y,s=28,marker='s',color='#269baa',edgecolor='white',linewidth=.5,zorder=6)
    if l.get('main_inlet') and l['area_km2']>=70:line(l['main_inlet']['mainstem_cell_ids'],color='#269baa',lw=1,zorder=5)
for s in r['storage_candidates']:
    x,y=s['low_cell'];ax.scatter(x,y,s=28,marker='D',color='#c17c3e',edgecolor='white',linewidth=.45,zorder=6)
for label,x,y in [('C1',82,63),('C2',10,55),('C3',5,-6),('C4',-120,52),('C5',-47,-9),('C6',87,-32),('C7',-5,-79)]:
    ax.text(x,y,label,ha='center',va='center',fontsize=13,weight='bold',color='#243339',path_effects=[withStroke(linewidth=3,foreground='#ffffffb0')],zorder=8)
ax.set_xticks(np.arange(-180,181,60));ax.set_yticks(np.arange(-90,91,30));ax.tick_params(labelsize=9);ax.set_xlim(-180,180);ax.set_ylim(-90,90);ax.grid(alpha=.3,color='white',linewidth=.5)
ax.legend(handles=[Patch(fc='#bedbdc',label='代表流域'),Line2D([0],[0],color='#236b91',lw=2,label='河川の主流路候補'),Line2D([0],[0],marker='s',color='#269baa',lw=0,label='元地図の内陸水域'),Line2D([0],[0],marker='D',color='#c17c3e',lw=0,label='貯留・湖候補（未湛水）'),Line2D([0],[0],color='#747f9e',ls='--',label='C7 氷床下の地形診断')],loc='lower center',bbox_to_anchor=(.5,-.115),ncol=5,frameon=False,fontsize=10)
# G01 independent basin examples: preserved prior outlet IDs and actual seasonal land-runoff potentials.
g=[next(c for c in r['channels'] if c['outlet_id']==k) for k in [1994070,1622184,1553365]]
ax2=fig.add_axes([.055,.105,.48,.20])
x=np.arange(4)
for i,c in enumerate(g):ax2.bar(x+(i-1)*.22,c['seasonal_land_water_km3']['runoff'],width=.21,label=f"G01-{i+1} ({c['annual_runoff_potential_km3']:.1f}km³/年)",color=['#325c76','#5b9e9f','#ca985d'][i])
ax2.set_xticks(x,['春','夏','秋','冬']);ax2.set_ylabel('km³ / 比較季節');ax2.set_title('G01 南部：別々の3流域の流出可能量',fontsize=13,loc='left',weight='bold',color='#183f4a');ax2.legend(fontsize=9,loc='upper right',frameon=False);ax2.spines[['top','right']].set_visible(False);ax2.grid(axis='y',alpha=.2)
ax3=fig.add_axes([.59,.105,.35,.20])
for i,k in enumerate(['C1-S','C2-S','C6-E']):
    q=next(x for x in r['seasonal_climate_regions'] if x['id']==k);ax3.plot(x,q['seasonal_P_mm'],marker='o',lw=2,label=f"{k}  年{q['annual_P_mm']:.0f}mm",color=['#325c76','#5b9e9f','#ca985d'][i])
ax3.set_xticks(x,['春','夏','秋','冬']);ax3.set_ylabel('mm / 比較季節');ax3.set_title('年降水は近いが、乾季は違う',fontsize=13,loc='left',weight='bold',color='#183f4a');ax3.legend(fontsize=9,frameon=False);ax3.spines[['top','right']].set_visible(False);ax3.grid(axis='y',alpha=.2)
fig.text(.045,.055,'季節表示は北半球基準。南半球は逆季節。流量・水位・水質・用水・氷床は別途検証。',fontsize=11,color='#526d73')
fig.text(.045,.026,'R04海陸マスクおよびWORLD52流域IDを変更していない。数値は比較期間の量で、実時間のm³/sではない。',fontsize=10,color='#526d73')
p=P/'LIVS-WORLD-WATER-NETWORK-01.png';fig.savefig(p,dpi=145,facecolor=fig.get_facecolor());plt.close(fig)
Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)
