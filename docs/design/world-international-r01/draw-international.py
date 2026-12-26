import json
from pathlib import Path
import numpy as np, matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
from matplotlib.colors import to_rgb
from PIL import Image
D=Path(__file__).resolve().parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams['font.family']='Noto Sans CJK JP'
plt.rcParams['axes.unicode_minus']=False
read=lambda p:json.loads((D/p).read_text())
r=read('country-international-candidates.json');dist=read('international-review.json')
atlas=read('../world-borders-r01/atlas-review.json')['id_grid_index']
a=np.load(D/'../world-minashiro-r01/effective-atlas-candidate.npz')['territorial_index'];H,W=a.shape
la=np.linspace(89.9,-89.9,800);lo=np.linspace(-179.94,179.94,1600)
iy=((1-np.sin(np.radians(la)))*H/2).astype(int).clip(0,H-1)
ix=((lo+180)*W/360).astype(int).clip(0,W-1);g=a[np.ix_(iy,ix)]
by={x['country_id']:x['geographic_forum'] for x in r}
colors=dict(zip([f'RF{i:02}' for i in range(1,7)],['#4D9C9F','#5376B1','#C49253','#A67CA9','#B96B75','#819B67']))
lut=np.array([to_rgb('#E4EAF0' if k=='OCEAN' else colors.get(by.get(k),'#E0E0DE')) for k in atlas])
p=lut[g];edge=(g!=np.roll(g,1,axis=0))|(g!=np.roll(g,1,axis=1));p[edge]*=.68
fig=plt.figure(figsize=(13.7,9),facecolor='#F5F4F0',dpi=150)
fig.text(.045,.95,'LIVS ｜ 国際機関・地域協議・二国間関係',fontsize=23,fontweight='bold',color='#243849')
fig.text(.045,.912,'172国候補 ｜ 7世界機関・6地域協議会・6共同通貨枠・359二国間協議候補',fontsize=12,color='#596975')
fig.text(.045,.881,'地図：地域協議会の地理的な招待範囲（加盟・国交・国境の確定ではない）',fontsize=11,color='#243849')
ax=fig.add_axes([.065,.465,.87,.397]);ax.imshow(p,extent=(-180,180,-90,90));ax.axis('off')
names={f'RF{i:02}':f'C{i}系協議会' for i in range(1,7)}
ax.legend(handles=[Patch(facecolor=colors[k],label=f'{names[k]}：{dist["regional_counts"][k]}国') for k in colors],ncol=3,loc='lower center',bbox_to_anchor=(.5,-.14),frameon=False,fontsize=10)
ax=fig.add_axes([.05,.075,.49,.28]);ax.axis('off');ax.set_title('国際協力の三層：役割・権限を分ける',loc='left',fontsize=13)
for i,(title,desc,co) in enumerate([('世界機関 7','外交協議・通商・保健・教育・環境・交通通信・救援','#D5E2E7'),('地域協議 6','地域交通・貿易・学術・環境 ／ 共同通貨枠6は別','#E6DBCA'),('二国間議題 359','国境近傍・市場調査・留学や旅行等の協議候補','#CADBD7')]):
 y=.85-i*.31
 ax.text(.01,y,title,fontsize=11,fontweight='bold',transform=ax.transAxes,va='center')
 ax.text(.28,y,desc,fontsize=10,transform=ax.transAxes,va='center',bbox=dict(facecolor=co,edgecolor='none',boxstyle='round,pad=.4'))
ax=fig.add_axes([.63,.12,.31,.24],facecolor='#F5F4F0');ax.set_title('同じ品目：協定版と時期で関税が変わる',loc='left',fontsize=12)
for i,(n,v) in enumerate([('発効前',1000),('発効中・適格',300),('離脱後・新規',1000)]):
 ax.barh(i,v,color='#5376B1' if i!=1 else '#4D9C9F',height=.53)
 ax.text(v+20,i,f'{v:,}',fontsize=11,va='center')
ax.set_yticks(range(3),['発効前','発効中・適格','離脱後・新規']);ax.invert_yaxis();ax.set_xlim(0,1150);ax.set_xticks([0,300,600,900]);ax.set_xlabel('関税：最小通貨単位（請求10,000）');ax.spines[['top','right','left']].set_visible(False)
fig.text(.045,.032,'※ すべて架空の制度・協議候補・試験値。実加盟、条約、国交、移動経路、実税率、ゲーム実装ではない。',fontsize=10,color='#596975')
path=D/'LIVS-WORLD-INTERNATIONAL-01.png';fig.savefig(path,dpi=150);plt.close(fig)
Image.open(path).convert('RGB').quantize(colors=256).save(path,optimize=True)
