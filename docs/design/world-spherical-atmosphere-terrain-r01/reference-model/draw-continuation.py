from pathlib import Path
import numpy as np,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
p=Path(__file__).parent;q=json.loads((p/'comparison56/model-56d-review.json').read_text())
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':12,'figure.facecolor':'white'})
labels={'EE':'地球半径・365日年','LE':'LIVS半径・365日年','EL':'地球半径・56日年','LL':'LIVS半径・56日年'}
colors={'EE':'#617c9a','LE':'#158268','EL':'#bd9453','LL':'#8c549b'}
fig,axes=plt.subplots(2,2,figsize=(13,9))
fig.suptitle('WORLD118｜温暖海面からの56日間・半径×年長比較',fontsize=21,weight='bold',y=.97)
for c in ['EE','LE','EL','LL']:
 d=q['cases'][c]['daily'];x=[r['elapsed_day'] for r in d]
 axes[0,0].plot(x,np.cumsum([r['daily_precip_mm'] for r in d]),label=labels[c],color=colors[c],lw=2.3)
 axes[0,1].plot(x,[r['water_path_snapshot_kg_m2'] for r in d],label=labels[c],color=colors[c],lw=2.3)
 axes[1,0].plot(x,[r['T2m_daily_mean_C'] for r in d],label=labels[c],color=colors[c],lw=2.3)
 axes[1,1].plot(x,[r['max_wind_speed_m_s'] for r in d],label=labels[c],color=colors[c],lw=2.3)
for ax in axes.flat:ax.axvline(14,color='#777777',ls=':',lw=1)
for ax,title,unit in zip(axes.flat,['累積降水（実際の日平均から）','大気水蒸気柱（各日末）','地表付近の平均気温','最大風速（全格子・全層）'],['mm','kg/m²','°C','m/s']):
 ax.set_title(title,fontsize=14);ax.set_ylabel(unit);ax.set_xlabel('計算経過日数');ax.set_xticks([1,14,28,42,56]);ax.grid(alpha=.22)
axes[0,0].legend(loc='upper left',fontsize=10,frameon=False,ncol=2)
e=q['factorial_effects']['P_total_mm']; fig.text(.045,.055,f'56日累積降水の主効果：小半径 {e["radius_main"]:+.2f}mm、短年 {e["year_main"]:+.2f}mm、交互作用（差の差） {e["interaction"]:+.2f}mm。',fontsize=12,color='#174b45')
fig.text(.045,.025,'同一温暖SST（全球平均292K）、全海洋・初期大気乾燥・T21・10分刻み。LIVS地形、平衡、正式気候採用は未成立。',fontsize=11,color='#4b4b4b')
fig.subplots_adjust(left=.10,right=.97,top=.88,bottom=.125,hspace=.43,wspace=.28);fig.savefig(p/'LIVS-WORLD118-56d-factorial.png',dpi=145);plt.close(fig)
