import json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from pathlib import Path
D=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','font.size':12,'axes.spines.top':False,'axes.spines.right':False})
r=json.loads((D/'commerce-review.json').read_text())
cat=['grocery','diner','repair','clothes','leisure']; labels=['家庭用食品','外食','修理','衣料','娯楽']
fs=['base','staff','access_supply','both']; names=['基準','人材枠を増加','供給・アクセス改善','併用']; col=['#63748b','#e6a14d','#4bb5ab','#5a65b3']
fig,axs=plt.subplots(1,2,figsize=(14,6),gridspec_kw={'width_ratios':[1.15,1]})
fig.patch.set_facecolor('#f9fafb')
for j,(s,name,c) in enumerate(zip(fs,names,col)):
    v=[100*r['world'][s][k]['service_ceiling']/r['world'][s][k]['demand'] for k in cat]
    axs[0].barh(np.arange(5)+(j-1.5)*.18,v,height=.17,label=name,color=c)
axs[0].set_yticks(np.arange(5),labels);axs[0].invert_yaxis();axs[0].set_xlim(0,100);axs[0].set_xlabel('需要に対する提供上限（%）');axs[0].set_title('5分類・4条件の仮想比較',loc='left',fontweight='bold');axs[0].legend(loc='lower right',fontsize=9);axs[0].grid(axis='x',alpha=.18)
for j,(k,name,c) in enumerate([('urban','都市356区','#426f98'),('rural','地方172区','#549a73')]):
    v=[100*r[k]['base'][x]['service_ceiling']/r[k]['base'][x]['demand'] for x in cat]
    axs[1].barh(np.arange(5)+(j-.5)*.3,v,height=.28,color=c,label=name)
axs[1].set_yticks(np.arange(5),labels);axs[1].invert_yaxis();axs[1].set_xlim(0,100);axs[1].set_xlabel('需要に対する提供上限（%）');axs[1].set_title('都市・地方の基準条件',loc='left',fontweight='bold');axs[1].legend(loc='lower right',fontsize=10);axs[1].grid(axis='x',alpha=.18)
fig.suptitle('LIVS WORLD96 ｜ 商業・飲食・地域サービス',x=.04,y=.97,ha='left',fontsize=21,fontweight='bold')
fig.text(.04,.906,'172国域・528需要区・5億人の既存需要を維持。実際の店舗数・在庫・所得・道路は未確定。',fontsize=11)
fig.text(.04,.035,'設計試験のみ：比率は仮の労働・供給・アクセス条件による上限。実際の不足率や売上ではない。',fontsize=10,color='#596477')
fig.subplots_adjust(top=.81,bottom=.17,left=.10,right=.97,wspace=.35)
fig.savefig(D/'world96-commerce.png',dpi=150,facecolor=fig.get_facecolor())
