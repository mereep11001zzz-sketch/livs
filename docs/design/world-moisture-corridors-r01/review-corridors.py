#!/usr/bin/env python3
"""Review maps of actual aggregate source attribution versus proposed corridor paths."""
from pathlib import Path
import json,math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,colors
from matplotlib.lines import Line2D
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent
r=json.loads((P/'corridor-review.json').read_text());plan={x['id']:x for x in json.loads((P/'corridor-plan.json').read_text())['plans']}
result=json.loads((P/'adjustment-review.json').read_text())
a=np.load(P/'moisture-attribution.npz');z=np.load(D/'world-elevation-r01/elevation-candidate.npz');l=z['landmask'];h=z['height_m']
before={x['id']:x for x in result['baseline']};after={x['id']:x for x in result['candidate']}
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['font.family']='Noto Sans CJK JP'
fig=plt.figure(figsize=(15,10),facecolor='#f6f3ec');fig.text(.045,.958,'LIVS  |  不足4地域の水分経路比較 01',fontsize=25,weight='bold',color='#183f4a')
fig.text(.045,.921,'海からの水分供給と地形を診断。青線＝集約輸送の代表経路、橙破線＝追加輸送の比較案。数値は比較年',fontsize=12,color='#526d73')
limits={'C1-S':(68,95,8,37),'C2-M':(-10,31,40,62),'C4-P':(-137,-79,20,57),'C5-S':(-88,-48,-51,-23)}
headings={'C1-S':'C1 南部季節雨平野｜季節風の前後を検証','C2-M':'C2 中部河川平野｜西方からの低い経路','C4-P':'C4 中央大平原｜高山を避け南方から','C5-S':'C5 南部草原｜東岸の短い水分経路'}
cmap=colors.LinearSegmentedColormap.from_list('height',['#d7dfb9','#b9c89b','#d7bd8c','#b68b65','#b38775','#e8e2d4'])
for i,row in enumerate(r['targets']):
 k=row['id'];lo,hi,la,lb=limits[k];pos=[.045+(i%2)*.48,.53-.40*(i//2),.44,.325]
 ax=fig.add_axes(pos);bx=np.linspace(lo,hi,800);by=np.linspace(lb,la,500)
 ix=((bx+180)*3000/360).astype(int)%3000;iy=np.clip(((1-np.sin(np.radians(by)))*1500/2).astype(int),0,1499);m=l[np.ix_(iy,ix)];hh=np.where(m,h[np.ix_(iy,ix)],np.nan);ax.set_facecolor('#d9e9ee')
 ax.imshow(hh,extent=[lo,hi,la,lb],cmap=cmap,norm=colors.Normalize(0,6500),aspect='auto',interpolation='nearest')
 # Ocean contribution heatmap on annual aggregate: normalized within this region, not concentration.
 sy=np.clip(((1-np.sin(np.radians(by)))*300/2).astype(int),0,299);sx=((bx+180)*600/360).astype(int)%600
 om=a[k+'_annual_ocean'][np.ix_(sy,sx)];norm=om/max(float(om.max()),1e-20)
 # Transparency based on source contribution intensity. Only where actual native sea.
 rgba=np.zeros((*norm.shape,4));rgba[:,:,:3]=[.12,.50,.71];rgba[:,:,3]=np.where(m,0,np.clip(np.sqrt(norm)*.75,0,.75))
 ax.imshow(rgba,extent=[lo,hi,la,lb],aspect='auto',interpolation='nearest')
 trace=np.array(row['annual']['path_lon_lat'] if k=='C5-S' else row['peak']['path_lon_lat'])
 ax.plot(trace[:,0],trace[:,1],color='#15658b',lw=2.4,zorder=4)
 ax.scatter([trace[0,0]],[trace[0,1]],s=24,facecolor='#15658b',edgecolor='white',zorder=5)
 if 'path_lon_lat' in plan[k]:
    prop=np.array(plan[k]['path_lon_lat']);ax.plot(prop[:,0],prop[:,1],ls='--',color='#bf632a',lw=2.5,zorder=6);ax.scatter([prop[0,0]],[prop[0,1]],s=24,facecolor='#bf632a',edgecolor='white',zorder=7)
 x,y=row['target_lon_lat'];ax.scatter([x],[y],s=115,facecolor='none',edgecolor='#213e42',lw=2.2,zorder=8)
 ax.set_xlim(lo,hi);ax.set_ylim(la,lb);ax.set_xticks(np.linspace(lo,hi,4));ax.set_yticks(np.linspace(la,lb,4));ax.tick_params(labelsize=8)
 ax.set_title(headings[k],loc='left',fontsize=12,weight='bold',color='#183f4a',pad=7)
 old=before[k]['values']['p'];new=after[k]['values']['p'];goal=row['min_required_mm'];s=f'降水 {old:.0f} → {new:.0f} mm  ／ 基準 {goal:.0f}以上'
 if k=='C4-P':s+=f"  •  西側経路最高{row['peak']['path_max_land_elevation_m']:.0f}m → 南側案{plan[k]['path_max_land_elevation_m']:.0f}m"
 elif k=='C1-S':s+='  •  春・秋の季節風を調整'
 elif k=='C5-S':s+='  •  混合海陸セルのためピーク経路は未解像'
 ax.text(.012,.974,s,transform=ax.transAxes,ha='left',va='top',fontsize=9.4,color='#173b4b',bbox=dict(fc='#fffcf2ec',ec='none',pad=4),zorder=10)
fig.legend(handles=[Line2D([0],[0],color='#15658b',lw=2.4,label='集約データから求めた代表経路（青の濃淡は海の蒸発寄与）'),Line2D([0],[0],color='#bf632a',ls='--',lw=2.5,label='低い地形を通る比較案'),Line2D([0],[0],marker='o',markerfacecolor='none',color='#213e42',ls='none',label='比較地域')],loc='lower left',bbox_to_anchor=(.04,.052),ncol=2,frameon=False,fontsize=9.4)
fig.text(.045,.024,f"全17地域：{result['baseline_count']} → {result['candidate_count']} 成立／退行 {len(result['regressions'])}地域。単一海流線・個々の水蒸気粒子の軌跡ではない。",fontsize=10,color='#526d73')
p=P/'LIVS-WORLD-MOISTURE-CORRIDORS-01.png';fig.savefig(p,dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
Image.open(p).convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(p,optimize=True)

