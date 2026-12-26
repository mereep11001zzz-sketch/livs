from pathlib import Path
import csv,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap,BoundaryNorm
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
r=json.load(open(P/'review.json')); c=list(csv.DictReader(open(P/'countries.tsv'),delimiter='\t'));hubs=list(csv.DictReader(open(P/'urban-centers.tsv'),delimiter='\t'))
a=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];H,W=a.shape
la=np.linspace(89.9,-89.9,900);lo=np.linspace(-179.94,179.94,1800)
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1);ix=((lo+180)*W/360).astype(int).clip(0,W-1)
g=a[np.ix_(iy,ix)]
lut=np.array([-2]+[float(x['urban_percent']) for x in c]+[-1,-1]);p=lut[g]
bounds=[-3,-1.5,-.5,55,65,70,75,80,95]
colors=['#172e42','#e4e9ed','#b8c9b4','#94bd9b','#d0db9a','#e9bc72','#e68e58','#c56a63']
fig=plt.figure(figsize=(14,9),facecolor='#f3f5f5')
fig.text(.035,.95,'LIVS / WORLD73　国と都市の原型',fontsize=25,color='#173149',weight='bold')
fig.text(.035,.907,'172か国候補 ｜ 都市人口3.5億人（70%） ｜ 都市以外1.5億人（30%）',fontsize=15,color='#476171')
ax=fig.add_axes([.035,.335,.93,.545])
def base(ax):
 ax.imshow(p,extent=(-180,180,-90,90),cmap=ListedColormap(colors),norm=BoundaryNorm(bounds,len(colors)),interpolation='nearest')
 bd=(g!=np.roll(g,1,0))|(g!=np.roll(g,1,1));bd&=(g>0)&(g<=172)
 overlay=np.zeros((*g.shape,4));overlay[bd]=[.08,.15,.20,.35]
 ax.imshow(overlay,extent=(-180,180,-90,90),interpolation='nearest')
 ax.set_xticks([]);ax.set_yticks([])
 for s in ax.spines.values():s.set_visible(False)
def plot_hubs(ax,z):
 for h in sorted(z,key=lambda h:int(h['center_population']),reverse=True):
  x,y=float(h['longitude']),float(h['latitude']);s=4+18*max(0,int(h['center_population'])/1e6)**.65
  ax.scatter([x],[y],s=s,marker='o' if h['primary']=='True' else 's',c='#fff7dd' if h['primary']=='True' else '#385b78',edgecolors='#15354b',linewidths=.35,alpha=.9,zorder=5)
base(ax);plot_hubs(ax,hubs)
# sparse major-country labels, not all centers to keep map legible.
for id,offset in [('N01',(10,13)),('N03',(-2,-15)),('N06',(11,10)),('N08',(14,-4)),('N21',(-2,10)),('N26',(9,-12)),('N28',(2,-14)),('N17',(12,3)),('N10',(-4,12)),('N23',(12,2))]:
 h=next(x for x in hubs if x['country_id']==id and x['primary']=='True');cc=next(x for x in c if x['id']==id)
 ax.annotate(cc['country_ja'],(float(h['longitude']),float(h['latitude'])),xytext=offset,textcoords='offset points',fontsize=9,color='#142c3e',bbox=dict(boxstyle='round,pad=.15',fc='#f3f5f5',ec='none',alpha=.86),zorder=8)
ax.set_xlim(-180,180);ax.set_ylim(-90,90)
legend=fig.add_axes([.05,.298,.9,.031]);legend.axis('off')
for i,(co,lbl) in enumerate(zip(colors,['海','極地等','〜55%','55〜65%','65〜70%','70〜75%','75〜80%','80%以上'])):
 legend.add_patch(plt.Rectangle((i*.123,.27),.025,.58,color=co,transform=legend.transAxes));legend.text(i*.123+.031,.55,lbl,va='center',fontsize=10,transform=legend.transAxes)
fig.text(.05,.27,'色：国別都市人口比率　○ 主要都市候補　■ その他の地域拠点候補（点の大きさは都市中心人口案）',fontsize=11,color='#476171')
fig.text(.05,.231,'国名・都市名候補',fontsize=16,weight='bold',color='#173149')
examples=['N06','N08','N21','N26','N28','N17']
for i,id in enumerate(examples):
 t=next(k for k in c if k['id']==id); h=next(k for k in hubs if k['hub_id']==t['primary_hub'])
 yy=.197-i*.027
 fig.text(.05,yy,t['country_ja'],fontsize=11,color='#173149')
 fig.text(.21,yy,t['primary_city_ja'],fontsize=11,color='#173149')
 fig.text(.40,yy,f"{int(h['center_population'])/10000:,.1f}万人",fontsize=11,color='#476171')
fig.text(.60,.231,'ミナシロの都市網（候補）',fontsize=16,weight='bold',color='#173149')
fig.text(.60,.195,'人口327.6万人｜都市248.1万人（75.7%）\n千凪 84.0万人 ＋ 他の地域拠点2地点\nその他の地域都市・農村も人口を保持。',fontsize=12,color='#476171',linespacing=1.6,va='top')
fig.text(.05,.023,'356の拠点候補・172の主要都市名。首都の採用・道路・港・給水・都市の実際の面積と人口容量は未検証。',fontsize=10,color='#476171')
fn=P/'LIVS-WORLD-CITIES-01.png';fig.savefig(fn,dpi=145);plt.close(fig)
Image.open(fn).quantize(colors=256,method=2).save(fn,optimize=True)
