from pathlib import Path
import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap,BoundaryNorm
from PIL import Image
P=Path(__file__).resolve().parent;D=P.parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
r=json.load(open(P/'country-governance-candidates.json'));v=json.load(open(P/'review.json'))
a=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];H,W=a.shape
keys=['PR','PE','SP','CM','CO','CA'];col=['#172e42','#58a3a5','#cf8756','#8974ad','#769d74','#ae7890','#d2b65a','#e7e9ee']
lut=np.array([0]+[keys.index(x['constitutional_form_id'])+1 for x in r]+[7,7]);la=np.linspace(89.9,-89.9,900);lo=np.linspace(-179.94,179.94,1800)
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1);ix=((lo+180)*W/360).astype(int).clip(0,W-1)
g=a[np.ix_(iy,ix)];p=lut[g]
fig=plt.figure(figsize=(13.8,8.8),facecolor='#f3f5f5')
fig.text(.04,.95,'LIVS / WORLD80　各国の統治体制候補',fontsize=24,weight='bold',color='#173149')
fig.text(.04,.908,'172か国｜政府の形成6方式 × 地方自治4方式｜政府所在地172候補（別拠点12）',fontsize=14,color='#476171')
ax=fig.add_axes([.035,.338,.93,.545]);ax.imshow(p,extent=(-180,180,-90,90),cmap=ListedColormap(col),norm=BoundaryNorm(np.arange(-.5,8.5),len(col)),interpolation='nearest')
bd=(g!=np.roll(g,1,0))|(g!=np.roll(g,1,1));bd&=(g>0)&(g<=172)
over=np.zeros((*g.shape,4));over[bd]=[.08,.15,.20,.32];ax.imshow(over,extent=(-180,180,-90,90),interpolation='nearest')
for id,off in [('N08',(10,-7)),('N06',(10,10)),('N21',(-10,10)),('N26',(10,-8)),('N03',(-10,9)),('N18',(-8,-10))]:
 x=next(y for y in r if y['country_id']==id);a1,b=x['government_seat_coord'];ax.scatter([a1],[b],s=28,c='#fff7eb',edgecolors='#173149',zorder=5)
 ax.annotate(x['country_ja'],(a1,b),xytext=off,textcoords='offset points',fontsize=10,color='#173149',bbox=dict(boxstyle='round,pad=.15',fc='#f3f5f5',ec='none',alpha=.9),zorder=7)
ax.set_xticks([]);ax.set_yticks([])
for z in ax.spines.values():z.set_visible(False)
fig.text(.05,.295,'地図の色：政府の形成方式（候補）',fontsize=14,weight='bold',color='#173149')
names=['議会共和制','大統領制','半大統領制','立憲君主・議会制','合議・評議会制','行政主導・選任制']
leg=fig.add_axes([.045,.106,.56,.154]);leg.axis('off')
for i,(k,name) in enumerate(zip(keys,names)):
 x=(i%2)*.49;y=.86-i//2*.33
 leg.add_patch(plt.Rectangle((x,y-.08),.043,.16,color=col[i+1],transform=leg.transAxes))
 leg.text(x+.055,y,f'{name} {v["constitutional_models"][k]}国',fontsize=11,va='center',color='#173149',transform=leg.transAxes)
fig.text(.63,.295,'地方自治の構成は別軸',fontsize=14,weight='bold',color='#173149')
fig.text(.63,.257,'連邦 22｜分権 61\n中央集権 49｜小規模共同自治 40',fontsize=12,color='#476171',va='top',linespacing=1.7)
fig.text(.63,.16,'ミナシロ：立憲君主＋議会制・分権候補\n政府所在地：千凪（候補）',fontsize=11.5,color='#173149',va='top',linespacing=1.5)
fig.text(.045,.049,'選挙・任命・議会/評議会・地域権限・憲法改定・予算・司法手続きを別々に定義。',fontsize=11,color='#173149')
fig.text(.045,.021,'国の実際の憲法、元首/政府の個体、首都、法律、政治史、実ゲームは未確定。現実国の制度を移植していない。',fontsize=9.5,color='#476171')
fn=P/'LIVS-WORLD-GOVERNANCE-01.png';fig.savefig(fn,dpi=145);plt.close(fig);Image.open(fn).quantize(colors=256,method=2).save(fn,optimize=True)
