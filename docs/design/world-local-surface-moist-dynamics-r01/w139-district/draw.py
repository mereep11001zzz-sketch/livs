import json,csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
p=Path(__file__).resolve().parent;fp=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
q={s['scenario']:s for s in json.load(open(p/'results.json'))['summary']}
names=['W138_FIXED_PRIORITY','W138_ROTATION','DEFICIT_BUNDLE','ROTATION_STRESS','DEFICIT_STRESS','DEFICIT_STORAGE','DEFICIT_STORAGE_RESERVE','ROTATION_STORAGE_RESERVE']
labels=['固定順','交替順','不足優先束','交替＋障害','不足優先＋障害','設備容量増','設備＋備蓄','交替＋設備備蓄']
fig,axes=plt.subplots(2,2,figsize=(13,8),layout='constrained');fig.suptitle('WORLD139｜有限食材の配分・備蓄・生活供給障害',fontproperties=fp,fontsize=19)
for ax,k,title in zip(axes.flat,['individual_ok','person_gap','zero_meal_persondays','wasted_food_g'],['全食品群の個人食成立 /2688','個人最多−最少回数','食事0回の人日','食品廃棄・隔離g']):
 b=ax.bar(range(len(names)),[q[n][k] for n in names],color=['#8ea0aa','#748eb6','#3e9b8e','#c08062','#4d9c8f','#4d9c8f','#81a77e','#748eb6']);ax.set_title(title,fontproperties=fp);ax.set_xticks(range(len(names)),labels,fontproperties=fp,rotation=25,ha='right');ax.grid(axis='y',alpha=.2);ax.margins(y=.15)
 for x in b:ax.text(x.get_x()+x.get_width()/2,x.get_height(),str(int(x.get_height())),ha='center',va='bottom',fontsize=9)
fig.savefig(p/'WORLD139-fairness-storage.png',dpi=140)
fig,ax=plt.subplots(figsize=(11,5),layout='constrained');x=list(range(8))
for i,n in enumerate(names[:3]):
 a=q[n]['person_ok'];ax.bar([v+(i-1)*.24 for v in x],list(a.values()),.24,label=labels[i])
ax.set_xticks(x,[k.split('-')[-1] for k in a]);ax.set_ylabel('各個人食成立 /336',fontproperties=fp);ax.set_title('同じ有限入力1740食：配分方式を変更',fontproperties=fp,fontsize=17);ax.legend(prop=fp);ax.grid(axis='y',alpha=.2)
fig.savefig(p/'WORLD139-person-allocation.png',dpi=140)
if (p/'regional-results.json').exists():
 q={s['scenario']:s for s in json.load(open(p/'regional-results.json'))['summary']};names=list(q)
 fig,axes=plt.subplots(2,2,figsize=(13,8),layout='constrained');fig.suptitle('WORLD139｜未確定の地域計画ストレスを街区へ条件付き接続',fontproperties=fp,fontsize=18)
 for ax,k,title in zip(axes.flat,['individual_ok','person_min','zero_meal_persondays','clinic_final_unserved'],['個人食成立 /2688','最少個人の成立 /336','食事0回の人日','診療最終未成立']):
  b=ax.bar(range(len(names)),[q[n][k] for n in names],color='#549b98');ax.set_xticks(range(len(names)),[n.replace('REGION_PLAN_','') for n in names],rotation=30,ha='right',fontsize=8);ax.set_title(title,fontproperties=fp);ax.margins(y=.15)
  for x in b:ax.text(x.get_x()+x.get_width()/2,x.get_height(),str(int(x.get_height())),ha='center',va='bottom',fontsize=8)
 fig.savefig(p/'WORLD139-regional-stress.png',dpi=140)
