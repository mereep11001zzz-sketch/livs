import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
p=Path(__file__).resolve().parent
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':10})
rs=list(csv.DictReader(open(p/'new-five-policy-comparison.csv')))
ids=['P143','P144','P145','P146','P147']
names=[next(r['livs_name'] for r in rs if r['country_id']==x) for x in ids]
names=[n+'\n'+a for n,a in zip(names,['オマーン','UAE','クウェート','カタール','パレスチナ地域'])]
ss=['BASE','COMPACT','TRADE','DRY','LAND']; labels=['標準','高密度','高密度＋外部70%','乾燥感度','居住15%＋外部70%']; cs=['#A78D5C','#63899B','#5C9D86','#8275AF','#C77A66']
fig,axs=plt.subplots(1,3,figsize=(16.5,6.2),gridspec_kw={'width_ratios':[1.25,1.25,1.0]},layout='constrained')
y=np.arange(5); wid=.14
for ax,key,title in zip(axs[:2],['housing_shortfall','remaining_nominal_food_gap'],['住宅面積の不足（人口枠）','食料面積係数の不足（人口換算）']):
 for i,s in enumerate(ss):
  d=[next(r for r in rs if r['country_id']==x and r['scenario']==s) for x in ids]
  v=[100*int(r[key])/int(r['population_candidate']) for r in d]
  ax.barh(y+(i-2)*wid,v,height=wid*.92,color=cs[i],label=labels[i]); 
 ax.set_yticks(y,names if ax is axs[0] else ['']*5);ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xlabel('比較人口枠の不足（%）');ax.set_title(title,fontweight='bold');ax.grid(axis='x',alpha=.22);ax.set_axisbelow(True)
base=[next(r for r in rs if r['country_id']==x and r['scenario']=='BASE') for x in ids]
d=np.array([float(r['net_water_required_m3_day']) for r in base]);g=np.array([float(r['gross_water_required_m3_day_loss25']) for r in base])
axs[2].barh(y,g,color='#96BCCA',label='25%損失仮定の必要供給')
axs[2].barh(y,d,color='#416C83',label='必要正味水量')
axs[2].set_yticks(y,['']*5);axs[2].invert_yaxis();axs[2].set_title('必要水量（供給実測ではない）',fontweight='bold');axs[2].set_xlabel('m³ / 世界日');axs[2].grid(axis='x',alpha=.22);axs[2].legend(fontsize=8,loc='lower right')
axs[0].legend(fontsize=8,loc='upper right')
fig.suptitle('WORLD132 ｜ 新5国・土地用途を分離した条件付き成立比較',fontsize=17,fontweight='bold')
fig.text(.5,-.045,'粗い地形・W108旧気候・比較面積係数のみ。食料収量、輸入可能量、水源・処理・道路容量は未測定。',ha='center',fontsize=10)
fig.savefig(p/'LIVS-WORLD132-countries.png',dpi=135,bbox_inches='tight',pad_inches=.2)
