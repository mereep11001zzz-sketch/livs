from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager, patches
import json
from PIL import Image
D=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12})
v=json.loads((D/'land-rights-review.json').read_text())
fig=plt.figure(figsize=(11,8),facecolor='#f6f8fa')
fig.text(.055,.945,'LIVS  |  土地の所有と利用は別の状態',fontsize=23,weight='bold',color='#142d3c')
fig.text(.055,.902,'WORLD89 • 比較設計 / 実際の登記・地価・法令ではない',fontsize=12,color='#516977')
ax=fig.add_axes([.07,.52,.86,.30]);ax.set_facecolor('#f6f8fa')
order=['M','P','L','C','S']; count=[v['profile_counts'][i] for i in order]
labels=[v['profiles'][i][0] for i in order]
colors=['#407d99','#c69955','#768cb1','#579d78','#a47694']
bars=ax.barh(labels[::-1],count[::-1],color=colors[::-1],height=.58)
ax.set_xlim(0,54);ax.set_xticks([]);ax.tick_params(axis='y',length=0);[s.set_visible(False) for s in ax.spines.values()]
for b,n in zip(bars,count[::-1]):ax.text(n+.8,b.get_y()+b.get_height()/2,f'{n} 国',va='center',weight='bold')
fig.text(.055,.844,'172国の制度比較プロファイル（試験割付）',fontsize=15,weight='bold',color='#142d3c')
fig.text(.055,.47,'同じ区画で所有者だけが変わる場合（仮の売買）',fontsize=15,weight='bold',color='#142d3c')
ax=fig.add_axes([.055,.075,.89,.35]);ax.set_xlim(0,10);ax.set_ylim(0,4.25);ax.axis('off')
for x,title,owner,money,fill in [(0.1,'売買前','所有：A','A 5万 / B 90万リン','#f1e3cf'),(5.6,'売買後','所有：B','A 45万 / B 50万リン','#d9e9ef')]:
 ax.text(x+.1,3.95,title,fontsize=14,weight='bold')
 ax.add_patch(patches.FancyBboxPatch((x,0.5),4.2,3.05,boxstyle='round,pad=.08',edgecolor='#637b85',facecolor=fill))
 ax.text(x+.2,3.22,owner,fontsize=16,weight='bold')
 ax.text(x+.2,2.79,money,fontsize=12)
 ax.add_patch(patches.Rectangle((x+.25,1.16),3.7,1.22,edgecolor='#397b61',facecolor='#e0f2e8',lw=1.4))
 ax.text(x+.38,2.06,'賃借・利用：T（変わらない）',fontsize=11.5)
 ax.text(x+.38,1.54,'保護条件・通行権も維持',fontsize=11.5)
 ax.text(x+.22,.77,'区画ID・面積 1,000m²  同一',fontsize=11)
ax.annotate('',xy=(5.45,2.4),xytext=(4.4,2.4),arrowprops={'arrowstyle':'->','lw':2.5,'color':'#41586a'})
ax.text(4.93,2.75,'売買成立',ha='center',fontsize=11,weight='bold')
fig.text(.055,.035,'試験31件合格 • 所有・現利用・保護は別々に管理 • 実地籍の作成は未着手',fontsize=11,color='#516977')
out=D/'LIVS-WORLD-LAND-RIGHTS-01.png'
fig.savefig(out,dpi=150,bbox_inches='tight',pad_inches=.35)
im=Image.open(out).convert('RGB').quantize(colors=256);im.save(out,optimize=True)
