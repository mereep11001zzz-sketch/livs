from pathlib import Path
import json,numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
p=Path(__file__).parent
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,'font.size':12,'figure.facecolor':'white'})
fit=json.loads((p/'fit-review.json').read_text()); d=json.loads((p/'diagnostics-review.json').read_text())
colors=['#9a9ea8','#628caa','#167966']; names=['G：反転型','U：下層コピー','H：温度勾配']
fig,(ax,bx)=plt.subplots(2,1,figsize=(13,9),height_ratios=[1,1.25])
fig.suptitle('WORLD115 上層風候補 H｜実測勾配からの検証',fontsize=22,weight='bold',y=.97)
x=np.arange(3); w=.24
for k,n in enumerate(['G_delta','U_delta','candidate_delta']):
 values=[fit['sets'][s][n]['station_weighted_vector_rmse'] for s in ('train','holdout')]+[d['ERA5']['scores'][['G','U','candidate'][k]]['site_weighted_vector_rmse']]
 bars=ax.bar(x+(k-1)*w,values,w,label=names[k],color=colors[k])
 ax.bar_label(bars,fmt='%.2f',padding=4,fontsize=12)
ax.set_xticks(x,['IGRA 訓練\n11局季節','IGRA 保留\n5局季節','ERA5 単年参考\n17地点×4季節'])
ax.set_ylabel('ベクトル誤差 RMSE（m/s/km）')
ax.set_ylim(0,10.3);ax.grid(axis='y',alpha=.2);ax.legend(ncols=3,loc='lower center',bbox_to_anchor=(.5,1.03),frameon=False)
ax.text(1,9.6,'保留ではUより5.7%悪化',ha='center',color='#a13832',weight='bold',fontsize=13)
chosen=[('Abu Dhabi','JJA','アブダビ・夏'),('Abu Dhabi','DJF','アブダビ・冬'),('Salalah','JJA','サラーラ・夏'),('Tateno','DJF','館野・冬')]
rr=[next(r for r in fit['rows'] if (r['label'],r['season'])==(a,b)) for a,b,_ in chosen]
x=np.arange(len(rr)); w=.22
for k,(n,c,lab) in enumerate([('observed_gradient','#18263a','観測'),('G_delta',colors[0],'G'),('U_delta',colors[1],'U'),('candidate_delta',colors[2],'H')]):
 bx.bar(x+(k-1.5)*w,[r[n][0] for r in rr],w,color=c,label=lab)
bx.set_xticks(x,[n for _,_,n in chosen]);bx.set_ylabel('東向き風の高度勾配（m/s/km）')
bx.axhline(0,color='#444444',linewidth=.9);bx.grid(axis='y',alpha=.2);bx.legend(ncols=4,frameon=False,loc='upper right')
bx.set_title('代表例：夏の西向き剪断が残る（IGRA 850→700hPa）',fontsize=15)
fig.text(.06,.035,'注意：Hは有効1km輸送差。実測の700/850hPa風と同一ではない。ERA5は2001年のみ。降水調整・正式採用なし。',fontsize=11,color='#464646')
fig.subplots_adjust(left=.10,right=.96,bottom=.105,top=.84,hspace=.62)
fig.savefig(p/'LIVS-WORLD115-upper-validation.png',dpi=155)
plt.close(fig)
