from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import json
from PIL import Image
O=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12})
d=json.loads((O/'demography-review.json').read_text())
fig=plt.figure(figsize=(11,8),facecolor='#f6f8fa')
fig.text(.055,.945,'LIVS  |  人口・世代・家族をつなぐ',fontsize=23,weight='bold',color='#142d3c')
fig.text(.055,.903,'172国・528区・人口5億人 / 人口履歴と世帯構成は仮条件',fontsize=12,color='#516977')
fig.text(.055,.844,'10年齢ステップの履歴比較 → 現在へ前向きに再生',fontsize=15,weight='bold',color='#142d3c')
ax=fig.add_axes([.12,.54,.80,.26]);ax.set_facecolor('#f6f8fa')
v=d['historical_synthetic_totals'];x=[a['life_year'] for a in v];y=[a['population']/1e6 for a in v]
ax.plot(x,y,'o-',color='#397f94',lw=2.4,markersize=4);ax.set_xlim(-10.5,.5);ax.set_ylim(468,505);ax.set_xticks([-10,-8,-6,-4,-2,0]);ax.set_ylabel('人口（百万人）');ax.set_xlabel('年齢ステップ（世界暦・実年ではない）');ax.grid(axis='y',alpha=.2);ax.spines[['top','right']].set_visible(False)
ax.annotate(f'{y[0]:.1f}',(x[0],y[0]),xytext=(12,12),textcoords='offset points',weight='bold')
ax.annotate('500.0 基準固定',(0,500),xytext=(-15,-27),textcoords='offset points',ha='right',weight='bold')
fig.text(.055,.457,'世帯規模の比較（仮の同居世帯数）',fontsize=15,weight='bold',color='#142d3c')
ax=fig.add_axes([.13,.12,.79,.28]);ax.set_facecolor('#f6f8fa');labels=[f'{i}人' for i in range(1,7)];v=[d['household_counts'][str(i)]/1e6 for i in range(1,7)]
bars=ax.bar(labels,v,color='#5d9c7a',width=.65);ax.set_ylim(0,max(v)*1.17);ax.set_ylabel('世帯（百万）');ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.2)
for b,n in zip(bars,v):ax.text(b.get_x()+b.get_width()/2,n+1.7,f'{n:.1f}',ha='center',weight='bold')
fig.text(.055,.06,'1,720国年収支・240移動記録を再生／家族・履歴32仮検査合格',fontsize=12,color='#516977')
fig.text(.055,.025,'実際の年齢・家族・住戸・出生死亡史は未確定',fontsize=11,color='#516977')
p=O/'LIVS-WORLD-DEMOGRAPHY-01.png';fig.savefig(p,dpi=150,bbox_inches='tight',pad_inches=.3)
Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
