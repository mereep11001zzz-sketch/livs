from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap,BoundaryNorm
from PIL import Image
P=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
d=json.load(open(P/'population-review.json')); A=d['cell_area_km2']
p=np.load(P/'population-candidate.npz')['population']
a=np.load(P.parent/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index']
h,w=a.shape
la=np.linspace(89.9,-89.9,900);lo=np.linspace(-179.94,179.94,1800)
iy=((1-np.sin(np.radians(la)))*h/2).astype(int).clip(0,h-1)
ix=((lo+180)*w/360).astype(int).clip(0,w-1)
g=p[np.ix_(iy,ix)]/A; ag=a[np.ix_(iy,ix)]
g[ag==0]=-2;g[ag>172]=-1
bounds=[-3,-1.5,-.5,.001,10,30,75,150,300,600,1500]
colors=['#172e42','#e4e9ed','#b8bbae','#73988c','#8bbf8c','#d1df9c','#f7cd79','#f39157','#c94c46','#772548']
fig=plt.figure(figsize=(13.4,8.6),facecolor='#f3f5f5')
fig.text(.04,.952,'LIVS / WORLD72　初期人口の地理的分布',fontsize=23,color='#173149',weight='bold')
fig.text(.04,.912,'5億人 ｜ 172の国域候補 ｜ 平均79.3人/km²（国域のみ）',fontsize=14,color='#476171')
ax=fig.add_axes([.04,.337,.92,.55]);ax.imshow(g,extent=(-180,180,-90,90),cmap=ListedColormap(colors),norm=BoundaryNorm(bounds,len(colors)),interpolation='nearest');ax.set_xticks([]);ax.set_yticks([])
# outline country boundaries in muted gray
bd=(ag!=np.roll(ag,1,0))|(ag!=np.roll(ag,1,1));bd&=(ag>0)&(ag<=172)
overlay=np.zeros((*ag.shape,4));overlay[bd]=[.08,.15,.20,.22];ax.imshow(overlay,extent=(-180,180,-90,90),interpolation='nearest')
for sp in ax.spines.values():sp.set_visible(False)
legend=fig.add_axes([.07,.291,.87,.035]);legend.axis('off')
lbl=['海','極地等','0','0–10','10–30','30–75','75–150','150–300','300–600','600+']
for i,(c,t) in enumerate(zip(colors,lbl)):
    legend.add_patch(plt.Rectangle((i*.1,.29),.021,.55,color=c,transform=legend.transAxes))
    legend.text(i*.1+.027,.56,t,va='center',fontsize=8.6,transform=legend.transAxes)
fig.text(.08,.264,'人口密度（人/km²）、各セル約4.36km²。水・農地・地形・歴史候補を反映した試算。',fontsize=10,color='#476171')
rank=sorted(d['territories'],key=lambda x:-x['population'])[:6]
bar=fig.add_axes([.15,.061,.43,.169]);bar.set_facecolor('#f3f5f5')
for i,r in enumerate(rank[::-1]):
    val=r['population']/1e6;bar.barh(i,val,color='#227f82',height=.64);bar.text(val+.45,i,f'{val:.1f}百万人',va='center',fontsize=9)
bar.set_yticks(range(6),[r['name_ja'] or r['id'] for r in rank[::-1]],fontsize=10);bar.set_xlim(0,65);bar.set_xticks([]);bar.tick_params(length=0)
for s in bar.spines.values():s.set_visible(False)
fig.text(.04,.239,'人口の多い国域候補（上位6）',fontsize=12,weight='bold',color='#173149')
fig.text(.62,.223,'ミナシロ　328万人（候補）',fontsize=15,weight='bold',color='#173149')
fig.text(.62,.18,'国域候補の人口合計：500,000,000人\n172国域すべてに人口を配分\n都市候補点：172地点（首都・都市数は未確定）\n河川・湖近傍の候補点：123地点',fontsize=11,color='#476171',linespacing=1.65,va='top')
fig.text(.04,.021,'設計候補：実際の食料・給水能力や都市人口・ゲーム内人数を検証した結果ではない。',fontsize=9,color='#476171')
fn=P/'LIVS-WORLD-POPULATION-01.png';fig.savefig(fn,dpi=145);plt.close(fig)
im=Image.open(fn);im.quantize(colors=256,method=2).save(fn,optimize=True)
