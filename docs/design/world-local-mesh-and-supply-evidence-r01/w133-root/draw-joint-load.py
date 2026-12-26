import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
d=[x for x in csv.DictReader(open(P/'joint-delivery-screen.csv')) if x['country_id']=='P147']
plt.rcParams['font.family']='Noto Sans CJK JP'
f=[int(x['food_slot_5000_equiv']) for x in d];w=[int(x['water_slot_20m3']) for x in d]
labels=['他水源を管で供給\n道路は食料のみ','年間不足の平均を\n道路で運搬する仮定','半分の生活用水を\n道路で代替する仮定','全生活用水を\n道路で代替する仮定']
fig,ax=plt.subplots(figsize=(11,5.5));fig.subplots_adjust(left=.21,right=.97,bottom=.18,top=.91)
ax.barh(labels,f,color='#BF8A4B',label='食料 5,000食相当/枠')
ax.barh(labels,w,left=f,color='#4E8EAB',label='水 20m³/枠')
for i,(a,b) in enumerate(zip(f,w)):ax.text(a+b+15,i,f'{a+b:,}枠',va='center')
ax.set_xlim(0,2100);ax.invert_yaxis();ax.grid(axis='x',alpha=.2);ax.legend(loc='upper right');ax.set_xlabel('仮の配送枠 / 世界日（実輸送能力ではない）')
ax.set_title('WORLD133｜テルマリス・給水と食料の道路依存を分けて比較',fontsize=16)
fig.text(.5,.035,'名目上の配送単位だけ。重量・水源・道路・通行権・車両・所要時間は未確定。',ha='center',fontsize=10)
fig.savefig(P/'WORLD133-joint-load.png',dpi=150)
