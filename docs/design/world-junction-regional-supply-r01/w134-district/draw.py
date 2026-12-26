import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
p=Path(__file__).resolve().parent
rows=list(csv.DictReader(open(p/'daily.csv')))
names=['normal','road-delay','power','water','combined','combined-reserve']
labels=['通常','道路停止','停電','断水','複合停止','複合＋備蓄']
colors=['#279c96','#577eaf','#bd884c','#577cd4','#d75c55','#6f9961']
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fig,axes=plt.subplots(2,2,figsize=(11,7),layout='constrained')
fig.suptitle('WORLD134｜検証街区：14日間の有限供給比較',fontproperties=font,fontsize=20)
for ax,key,title,unit in zip(axes.flat,['meal_planned_ok','water_blocked','power_blocked','order_queue'],['計画された食事の成立（各日8回）','未成立の要求水量','未成立の要求電力量','配送待ち注文の残数'],['回','L','Wh','件']):
 for n,l,col in zip(names,labels,colors):
  d=[r for r in rows if r['scenario']==n]
  ax.plot([int(r['day'])+1 for r in d],[int(r[key]) for r in d],marker='o',ms=3,lw=1.7,alpha=.8,label=l,color=col)
 ax.set_title(title,fontproperties=font,fontsize=12);ax.set_ylabel(unit,fontproperties=font);ax.set_xticks(range(1,15));ax.grid(alpha=.22);ax.set_xlabel('世界日（1〜14）',fontproperties=font)
axes[0,0].legend(prop=font,fontsize=9,loc='lower right',ncol=2)
fig.savefig(p/'WORLD134-district-supply.png',dpi=170)
