import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap,BoundaryNorm
from PIL import Image
from pathlib import Path
import json,csv,numpy as np
P=Path(__file__).resolve().parent;D=P.parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
r=json.load(open(P/'currency-registry.json'));u=json.load(open(P/'currency-unions.json'))
a=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];H,W=a.shape
atlas=json.load(open(D/'world-borders-r01/atlas-review.json'))
hubs=list(csv.DictReader(open(D/'world-cities-r01/urban-centers.tsv'),delimiter='\t'))
labels=atlas['id_grid_index'];m={x['country_id']:x for x in r['country_assignments']};ug={x['id']:i+2 for i,x in enumerate(u)}
lut=np.array([0]+[ug.get(m[k]['primary_currency_id'],1) for k in labels[1:173]]+[8,8])
la=np.linspace(89.9,-89.9,900);lo=np.linspace(-179.94,179.94,1800)
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1);ix=((lo+180)*W/360).astype(int).clip(0,W-1)
g=a[np.ix_(iy,ix)]
p=lut[g];colors=['#172e42','#bfcfbe','#2ea5b1','#d98141','#d6b353','#7b83c2','#9a5bb3','#ce6a86','#e5e9ed']
fig=plt.figure(figsize=(13.8,8.7),facecolor='#f3f5f5')
fig.text(.04,.95,'LIVS / WORLD75　世界の通貨圏候補',fontsize=23,weight='bold',color='#173149')
fig.text(.04,.908,'172か国候補｜独自通貨132種＋共通通貨6種（40か国）｜国際決済候補5種',fontsize=14,color='#476171')
ax=fig.add_axes([.035,.337,.93,.545])
ax.imshow(p,extent=(-180,180,-90,90),cmap=ListedColormap(colors),norm=BoundaryNorm(np.arange(-.5,9.5),len(colors)),interpolation='nearest')
bd=(g!=np.roll(g,1,0))|(g!=np.roll(g,1,1));bd&=(g>0)&(g<=172)
overlay=np.zeros((*g.shape,4));overlay[bd]=[.08,.15,.20,.32]
ax.imshow(overlay,extent=(-180,180,-90,90),interpolation='nearest')
for cc,dy,dx in [('N21',11,-14),('N03',-14,0),('N06',10,12),('N26',-14,14),('N08',-5,14),('N10',-9,-16)]:
 h=next(x for x in hubs if x['country_id']==cc and x['primary']=='True');x=float(h['longitude']);y=float(h['latitude']);v=m[cc]
 ax.scatter([x],[y],s=28,c='#fff7ed',edgecolors='#173149',zorder=5)
 ax.annotate(v['display_code']+(' ミナシロ' if cc=='N08' else ''),(x,y),xytext=(dx,dy),textcoords='offset points',fontsize=10,color='#173149',bbox=dict(boxstyle='round,pad=.15',fc='#f3f5f5',ec='none',alpha=.92),zorder=7)
ax.set_xlim(-180,180);ax.set_ylim(-90,90);ax.set_xticks([]);ax.set_yticks([])
for s in ax.spines.values():s.set_visible(False)
fig.text(.05,.296,'■ 共通通貨圏（候補）',fontsize=14,weight='bold',color='#173149')
legend=fig.add_axes([.046,.075,.54,.19]);legend.axis('off')
for i,z in enumerate(u):
 col=i%2;row=i//2;x=col*.49;y=.88-row*.245
 legend.add_patch(plt.Rectangle((x,y-.075),.045,.15,color=colors[i+2],transform=legend.transAxes))
 legend.text(x+.061,y,f"{z['name']}  {z['code']}  ({len(z['members'])}か国)",fontsize=12,va='center',transform=legend.transAxes,color='#173149')
legend.add_patch(plt.Rectangle((.0,.055),.045,.14,color=colors[1],transform=legend.transAxes))
legend.text(.061,.115,'独自通貨（132か国）',fontsize=10.5,va='center',transform=legend.transAxes,color='#476171')
fig.text(.61,.296,'国際取引の主要通貨候補',fontsize=14,weight='bold',color='#173149')
fig.text(.61,.254,'AVR（アーヴェリア） / SRE（シュンレイ）\nSRV（セラヴァ） / SLV（ソラヴェ） / ELC',fontsize=11,color='#476171',va='top',linespacing=1.6)
fig.text(.61,.165,'ミナシロ：リン MNR（独自通貨）',fontsize=12,color='#173149',weight='bold')
fig.text(.61,.116,'各国の通貨と外貨交換は両立。\n為替・物価・通貨デザイン・正式加盟は今後設計。',fontsize=10.5,color='#476171',va='top',linespacing=1.6)
fig.text(.04,.025,'地理的なつながり・通貨割当の整合を検査した段階。実際の貿易・条約・国際流通量・為替レートは未確定。',fontsize=10,color='#476171')
fn=P/'LIVS-WORLD-CURRENCIES-01.png';fig.savefig(fn,dpi=145);plt.close(fig);Image.open(fn).quantize(colors=256,method=2).save(fn,optimize=True)
