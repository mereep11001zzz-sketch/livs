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
d=json.loads((O/'housing-review.json').read_text())['comparisons']
fig=plt.figure(figsize=(11,7.6),facecolor='#f6f8fa')
fig.text(.055,.945,'LIVS  |  住宅があっても住めるとは限らない',fontsize=22,weight='bold',color='#142d3c')
fig.text(.055,.895,'172国・528区・世帯約2.36億の比較枠 / 実住宅・実家賃ではない',fontsize=12,color='#516977')
fig.text(.055,.84,'仮条件による住戸と世帯の接続上限（サイズ＋費用を照合）',fontsize=15,weight='bold',color='#142d3c')
ax=fig.add_axes([.25,.39,.66,.39]);ax.set_facecolor('#f6f8fa')
order=[('low','低密度'),('mixed','混合密度'),('compact','高密度'),('mixed_cost_minus15pct','混合・費用−15%'),('mixed_repair_hold_halved','混合・修繕保留半減')]
for i,(k,label) in enumerate(order):
 r=d[k];a=r['size_and_affordability_ceiling']/1e6;b=r['unmatched_households_at_ceiling']/1e6
 ax.barh(i,a,color='#4b9273',height=.57);ax.barh(i,b,left=a,color='#d2b17d',height=.57)
 ax.text(a/2,i,f'{a:.1f}',ha='center',va='center',weight='bold',color='white')
 ax.text(a+b/2,i,f'{b:.1f}',ha='center',va='center',weight='bold')
ax.set_yticks(range(5),[x[1] for x in order]);ax.invert_yaxis();ax.set_xlim(0,244);ax.set_xticks([0,50,100,150,200]);ax.set_xlabel('世帯（百万）');ax.spines[['top','right','left']].set_visible(False);ax.tick_params(axis='y',length=0)
fig.text(.055,.305,'緑：条件が合う上限　　金：未接続世帯（実際の住居不足ではない）',fontsize=11.5,color='#516977')
fig.text(.055,.235,'小さな街区の仮例：空き住戸があっても不足は起きる',fontsize=14,weight='bold',color='#142d3c')
fig.text(.08,.16,'修繕前　2世帯入居・2世帯未接続・利用可能空室2・修繕中1',fontsize=12)
fig.text(.08,.11,'修繕後　3世帯入居・1世帯未接続・利用可能空室2',fontsize=12)
fig.text(.055,.04,'1,056件の独立照合＋32件の仮検査合格 • 実住戸・建築史・家賃は未確定',fontsize=11,color='#516977')
p=O/'LIVS-WORLD-HOUSING-01.png';fig.savefig(p,dpi=150,bbox_inches='tight',pad_inches=.3)
Image.open(p).convert('RGB').quantize(colors=256).save(p,optimize=True)
