import csv
import numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
d=list(csv.DictReader(open(P/'regional-district-quota.csv')))
ids=list(dict.fromkeys(x['scenario'] for x in d));names=['雨水＋食料輸入70%','灌漑＋一部外部供給','独立した外部水・食料','供給障害','高水使用作物','道路のみ共用']
a=np.array([[float(next(x['planned_meal_ok'] for x in d if x['scenario']==s and int(x['regional_season'])==i)) for i in range(1,5)] for s in ids])
b=np.array([[float(next(x['meal_units_consumed'] for x in d if x['scenario']==s and int(x['regional_season'])==i)) for i in range(1,5)] for s in ids])
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(1,2,figsize=(12,5.4));fig.subplots_adjust(left=.22,right=.98,bottom=.16,top=.82,wspace=.42)
for ax,ar,maxi,title in [(axs[0],a,112,'本人に紐づく食事予定 (最大112)'),(axs[1],b,336,'補助枠込みの食事単位 (最大336)')]:
 ax.imshow(ar/maxi,aspect='auto',vmin=0,vmax=1,cmap='RdYlGn')
 for i in range(6):
  for j in range(4):ax.text(j,i,f'{int(ar[i,j])}/{maxi}',ha='center',va='center',fontsize=10,color=('white' if ar[i,j]/maxi>.78 else 'black'))
 ax.set_xticks(range(4),['季節1','季節2','季節3','季節4'])
 ax.set_yticks(range(6),names if ax is axs[0] else ['S0','S1','S2','S3','S4','S5'])
 ax.set_title(title,fontsize=14)
fig.suptitle('WORLD134｜地域の条件付き充足率を街区の有限供給へ反映',fontsize=17)
fig.text(.5,.035,'各季節は独立した14日間の人工比較。実際の国・街区の配分や栄養、実ゲームではない。',ha='center',fontsize=10)
fig.savefig(P/'WORLD134-regional-district.png',dpi=150)
