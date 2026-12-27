import pandas as pd,matplotlib
from pathlib import Path
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
d=pd.read_csv(P/'dimensions.csv'); plt.rcParams['font.family']='Noto Sans CJK JP'
keys=[31,34,35,37,46,47,50]
labs=['最小胴幅','臀突位置幅','大転子位置幅','大腿最大囲面幅','大転子位置深さ','臀突位置深さ','大腿最大囲面深さ']
dd=d[(d.source=='AIST')&d.item.isin(keys)].set_index('item').loc[keys]
fig,ax=plt.subplots(figsize=(11,5.6),layout='constrained')
for sex,sign,color,label in [('male',-.13,'#146CAB','男性'),('female',.13,'#C43E64','女性')]:
 y=[i+sign for i in range(len(keys))]; x=dd[f'{sex}_p50']; err=[x-dd[f'{sex}_p5'],dd[f'{sex}_p95']-x]
 ax.errorbar(x,y,xerr=err,fmt='o',label=label,color=color,capsize=4,linewidth=2)
for xx,i in [(374.27,1),(299.42,5)]: ax.plot(xx,i,'x',color='#8F8020',ms=10,mew=3,label='旧M中央人工断面（高さ未対応）' if i==1 else None)
ax.set_yticks(range(len(keys)),labs);ax.invert_yaxis();ax.set_xlabel('公表寸法 mm | 点=中央値、範囲=5～95パーセンタイル');ax.legend();ax.grid(alpha=.2); ax.set_title('AIST/HQL 2003 公表集団統計｜異なる測定面を分ける（個人の体型ではない）')
fig.savefig(P/'WORLD135-measurement-basis.png',dpi=145)
