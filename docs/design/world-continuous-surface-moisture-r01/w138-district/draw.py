import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
p=Path(__file__).resolve().parent
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
q={s['scenario']:s for s in json.load(open(p/'results.json'))['summary']}
names=['FULL_FRESH_112','MIXED_112','MIXED_NO_SUB_112','MIXED_COLD_FAIL_112','STABLE_COLD_FAIL_112','SHORT_112','NO_BREAK_112','LOW_FREIGHT_112']
labels=['生鮮','混合','代替なし','混合・冷蔵停止','保存食・冷蔵停止','供給65%','休憩不可','貨物1枠']
fig,axes=plt.subplots(2,2,figsize=(13,8),layout='constrained')
fig.suptitle('WORLD138｜8人×112日の有限食品群・調理・配膳比較',fontproperties=font,fontsize=19)
for ax,k,title in zip(axes.flat,['individual_ok','substituted_meals','grocery_waste_g','individual_blocked'],['全食品群を使った個人食成立 / 2,688','代替材料を使った成立','食品廃棄・隔離 (g)','個人食不成立']):
 bars=ax.bar(range(len(names)),[q[n][k] for n in names],color=['#889ca2','#479e98','#cc7d60','#bc8759','#76a78a','#ba6a69','#9f8db4','#678fb4'])
 ax.set_title(title,fontproperties=font);ax.set_xticks(range(len(names)),labels,fontproperties=font,rotation=26,ha='right');ax.margins(y=.16);ax.grid(axis='y',alpha=.2)
 for b in bars:ax.text(b.get_x()+b.get_width()/2,b.get_height(),str(int(b.get_height())),ha='center',va='bottom',fontsize=8)
fig.savefig(p/'WORLD138-food-groups.png',dpi=140)
# Compare per-person allocation. Keep fixed names readable.
fig,ax=plt.subplots(figsize=(10,5),layout='constrained');x=list(range(8));cases=['SHORT_112','SHORT_FIXED_PRIORITY_112'];ls=['日ごと優先順交替','固定順']
for i,n in enumerate(cases):
 ids=list(q[n]['per_person']);vals=[q[n]['per_person'][a]['ok'] for a in ids]
 ax.bar([z+(i-.5)*.35 for z in x],vals,.35,label=ls[i])
ax.set_xticks(x,[i.split('-')[-1] for i in ids]);ax.set_ylabel('個人食成立 /336',fontproperties=font);ax.legend(prop=font);ax.set_title('同じ65%供給：配膳・割当順による個人差',fontproperties=font,fontsize=16);ax.set_ylim(0,360);ax.grid(axis='y',alpha=.2)
fig.savefig(p/'WORLD138-individual-allocation.png',dpi=140)
if (p/'regional-results.json').exists():
 q={s['scenario']:s for s in json.load(open(p/'regional-results.json'))['summary']};names=[n for n in q if n.startswith('REGION_')]
 fig,axes=plt.subplots(1,3,figsize=(13,5),layout='constrained');fig.suptitle('WORLD138｜地域の穀物・豆類・油と街区の個人食',fontproperties=font,fontsize=17)
 for ax,k,title in zip(axes,['individual_ok','pulse_g_consumed','oil_g_consumed'],['個人食成立 / 2688','豆類消費量 g','油消費量 g']):
  bars=ax.bar(range(len(names)),[q[n][k] for n in names],color='#49958f');ax.set_title(title,fontproperties=font);ax.set_xticks(range(len(names)),[n.removeprefix('REGION_') for n in names],rotation=28,ha='right',fontsize=8);ax.margins(y=.15)
  for b in bars:ax.text(b.get_x()+b.get_width()/2,b.get_height(),str(int(b.get_height())),ha='center',va='bottom',fontsize=8)
 fig.savefig(p/'WORLD138-regional-groups.png',dpi=140)
