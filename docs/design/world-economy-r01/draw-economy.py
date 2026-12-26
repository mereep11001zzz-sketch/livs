import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import ListedColormap,BoundaryNorm
from PIL import Image
from pathlib import Path
import json,numpy as np
P=Path(__file__).resolve().parent;D=P.parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
r=json.load(open(P/'country-economic-candidates.json'));review=json.load(open(P/'review.json'));loc=json.load(open(P/'local-basket-comparison.json'))
a=np.load(D/'world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];H,W=a.shape
la=np.linspace(89.9,-89.9,900);lo=np.linspace(-179.94,179.94,1800);iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1);ix=((lo+180)*W/360).astype(int).clip(0,W-1)
g=a[np.ix_(iy,ix)];lut=np.array([-2]+[x['gross_purchasing_power_ratio'] for x in r]+[-1,-1]);p=lut[g]
colors=['#172e42','#e4e9ed','#d28770','#e9bd83','#e3d59a','#8eb7a3','#377c83'];bounds=[-3,-1.5,-.5,.30,.55,.8,1.05,10]
fig=plt.figure(figsize=(13.4,8.8),facecolor='#f3f5f5')
fig.text(.04,.948,'LIVS / WORLD77　各国の生活と購買力の差',fontsize=23,weight='bold',color='#173149')
fig.text(.04,.906,'172国のシナリオ候補　｜　同じ労働と14日分の生活バスケットを比較（ミナシロ＝1.00）',fontsize=13,color='#476171')
ax=fig.add_axes([.035,.34,.93,.54]);ax.imshow(p,extent=(-180,180,-90,90),cmap=ListedColormap(colors),norm=BoundaryNorm(bounds,len(colors)),interpolation='nearest')
bd=(g!=np.roll(g,1,0))|(g!=np.roll(g,1,1));bd&=(g>0)&(g<=172)
over=np.zeros((*g.shape,4));over[bd]=[.08,.15,.20,.3];ax.imshow(over,extent=(-180,180,-90,90),interpolation='nearest')
ax.set_xticks([]);ax.set_yticks([])
for sp in ax.spines.values():sp.set_visible(False)
ax.annotate('ミナシロ 1.00',(130.74,35.59),xytext=(15,-5),textcoords='offset points',fontsize=10,color='#173149',bbox=dict(boxstyle='round,pad=.15',fc='#f3f5f5',ec='none',alpha=.92))
leg=fig.add_axes([.065,.29,.87,.035]);leg.axis('off')
for i,(co,label) in enumerate(zip(colors,['海','極地等','0.30未満','0.30–0.55','0.55–0.80','0.80–1.05','1.05以上'])):
 leg.add_patch(plt.Rectangle((i/7,.18),.025,.62,color=co,transform=leg.transAxes));leg.text(i/7+.033,.5,label,va='center',fontsize=9.2,transform=leg.transAxes)
fig.text(.045,.257,'国内の価格差の比較例：ミナシロ',fontsize=14,weight='bold',color='#173149')
fig.text(.045,.222,'同じ仕事・手取り104,960リン・数量。地域価格の差だけを変えた感度試算。',fontsize=10.2,color='#476171')
ax2=fig.add_axes([.16,.07,.43,.138]);ax2.set_facecolor('#f3f5f5')
yl=np.arange(3);b=[a['basket_MNR']/10000 for a in loc];ax2.barh(yl,b,height=.55,color='#377c83')
for i,v in enumerate(b):ax2.text(v+.12,i,f'{v:.2f}万リン',va='center',fontsize=10)
ax2.set_yticks(yl,['千凪','第二拠点の例','農村の例'],fontsize=11);ax2.invert_yaxis();ax2.set_xlim(0,9.2);ax2.set_xticks([]);ax2.tick_params(length=0)
for s in ax2.spines.values():s.set_visible(False)
fig.text(.64,.257,'世界の差は固定しない',fontsize=14,weight='bold',color='#173149')
fig.text(.64,.218,'購買力候補：0.168〜1.326（約7.9倍）\n職種・労働時間・資産・公共サービスは別条件。\n地図は実際のGDP・所得・貧困率・為替ではない。',fontsize=11,color='#476171',va='top',linespacing=1.7)
fig.text(.045,.024,'設計上の入力例。実際の各国・各都市の所得、家賃、公共施設、資源供給、為替レートは未確定。',fontsize=9,color='#476171')
fn=P/'LIVS-WORLD-ECONOMY-01.png';fig.savefig(fn,dpi=145);plt.close(fig);Image.open(fn).quantize(colors=256,method=2).save(fn,optimize=True)
