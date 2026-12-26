#!/usr/bin/env python3
from pathlib import Path
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.font_manager import fontManager
from matplotlib.patheffects import withStroke
from PIL import Image
P=Path(__file__).resolve().parent
d=np.load(P/'resources-candidate.npz');r=json.load(open(P/'resource-review.json'))
fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.spines.top':False,'axes.spines.right':False})
L=d['landmask'];H,W=L.shape
la=90-(np.arange(540)+.5)*180/540;lo=-180+(np.arange(1080)+.5)*360/1080
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1);ix=((lo+180)*W/360).astype(int);idx=np.ix_(iy,ix)
fig=plt.figure(figsize=(15,10.5),facecolor='#f5f4ef',layout='constrained')
gs=fig.add_gridspec(3,2,height_ratios=[1,1,.68])
ocean='#dce9ef';base='#d7d3c9'
def mapplot(ax,z,colors,labels,title):
    ax.imshow(z[idx],extent=[-180,180,-90,90],aspect='equal',cmap=ListedColormap(colors),vmin=0,vmax=len(colors)-1,interpolation='nearest')
    ax.set_title(title,loc='left',weight='bold',fontsize=16,color='#243e47')
    ax.set_xticks([]);ax.set_yticks([])
    for s in ax.spines.values():s.set_visible(False)
    ax.legend(handles=[Patch(fc=c,label=l) for c,l in zip(colors[2:],labels)],loc='upper center',bbox_to_anchor=(.5,-.015),frameon=False,ncol=2,fontsize=11,columnspacing=1.3)
a=np.where(L,1,0);a[d['rainfed']>0]=2;a[d['water_limited']>0]=3;a[d['irrigation_context']>0]=4
mapplot(fig.add_subplot(gs[0,0]),a,[ocean,base,'#5c9369','#e3ab64','#c77c56'],['天水農業候補','水不足・農業候補','水不足＋水辺近傍（要調査）'],'1　農業の成立条件')
f=d['forest_potential']>0;g=d['grazing_potential']>0
a=np.where(L,1,0);a[f]=2;a[g]=3;a[f&g]=4
mapplot(fig.add_subplot(gs[0,1]),a,[ocean,base,'#277654','#c4a454','#467f87'],['森林の潜在条件','放牧の潜在条件','両方の条件'],'2　森林・草地資源')
# Show only a categorical display precedence; actual geological bits remain separate.
a=np.where(L,1,0);b=d['prospect_bits']
for bit,i in [(4,2),(2,3),(8,4),(1,5)]:a[(b&bit)>0]=i
a[(b>0)&((b&(b-1))>0)]=6
mapplot(fig.add_subplot(gs[1,0]),a,[ocean,base,'#9a795a','#a8665e','#a790bf','#6c80b3','#58526e'],['古い基盤岩','造山帯','リフト帯','火成活動帯','複数調査候補'],'3　地質調査候補（鉱床は未確定）')
# Water proximity and site examples. Show potential not transport or confirmed supply.
a=np.where(L,1,0);a[d['drainage_near']>0]=2;a[d['waterbody_near']>0]=3;a[d['coast_near']>0]=4
ax=fig.add_subplot(gs[1,1]);mapplot(ax,a,[ocean,base,'#8db9b7','#497d9e','#b0a16c'],['流域経路近傍','内陸水面近傍','海岸近傍'],'4　水辺・海岸と街の立地例')
for site in r['representative_sites']:
    x,y=site['lon_lat'];k=site['id'].split('-')[-1];marker={'F':'o','P':'^','R':'s'}.get(k,'^')
    ax.scatter(x,y,marker=marker,s=45,facecolor='white',edgecolor='#1f3340',linewidth=1.2,zorder=5)
for key,x,y in [('C1',87,63),('C2',13,60),('C3',1,-5),('C4',-103,51),('C5',-49,-15),('C6',92,-36),('C7',0,-77)]:
    ax.text(x,y,key,color='#22343d',ha='center',weight='bold',fontsize=11,path_effects=[withStroke(linewidth=2.5,foreground='white')])
ax.text(-176,-85,'○農業　△海岸交流　□地質資源',fontsize=10,backgroundcolor='#f5f4ef')
ax=fig.add_subplot(gs[2,0]);v=r['lake_seasonality'][1];x=np.arange(4);spill=v['reference_spill_km3']
ax.bar(x,spill,color='#407a99',width=.55);ax.set_xticks(x,['区間1','区間2','区間3','区間4']);ax.set_ylabel('溢流量 km³（比較年）');ax.set_title('深い湖でも、下流に水が出ない季節がある',loc='left',fontweight='bold',fontsize=14)
for i,q in enumerate(spill):ax.text(i,q+.025,f'{q:.2f}',ha='center',fontsize=11)
ax.set_ylim(0,max(spill)*1.22)
ax=fig.add_subplot(gs[2,1]);ax.axis('off')
ax.text(.02,.85,'自然資源がある ≠ 利用できる ≠ 生産できる',fontsize=17,weight='bold',color='#243e47')
ax.text(.02,.63,'対象：全陸1,632,806セル',fontsize=13)
ax.text(.02,.45,f"立地例 {len(r['representative_sites'])} 地点。都市・国境・人口は未設定。",fontsize=13)
ax.text(.02,.12,f"湖G04-L02：最深部は最低 {v['min_depth_m']:.2f} m でも\n区間2・3の溢流は全6条件でゼロ。",fontsize=13)
fig.suptitle('LIVS｜WORLD65　資源と居住の成立条件\n同じ地形・気候・土壌から、用途別の候補を比較',fontsize=21,fontweight='bold',color='#243e47')
path=P/'LIVS-WORLD-RESOURCES-01.png';fig.savefig(path,dpi=130);plt.close(fig)
Image.open(path).convert('RGB').quantize(colors=256,dither=Image.Dither.NONE).save(path,optimize=True)
