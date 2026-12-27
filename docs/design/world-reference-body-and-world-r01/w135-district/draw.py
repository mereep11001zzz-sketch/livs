import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
p=Path(__file__).resolve().parent
samples=list(csv.DictReader(open(p/'daily.csv')))
r=json.load(open(p/'results.json'));q={s['scenario']:s for s in r['summary']}
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fig,axes=plt.subplots(2,2,figsize=(13,8),layout='constrained')
fig.suptitle('WORLD135｜56日連続・季節を越える供給・交通・施設稼働',fontproperties=font,fontsize=20)
names=['S2_IRRIG_FULL','S3_DISRUPT','S3_COMBINED','S3_COMBINED_RESERVE']
jp=['地域供給充足','地域供給不足','地域＋街区複合障害','複合＋追加備蓄']
colors=['#299c97','#c58b48','#cc595a','#618dce']
for ax,k,title,unit in zip(axes.flat,['meal_planned_ok','tank_l','order_queue','facility_closed'],['計画食事成立（各日8）','タンク残水','未完了の配送注文','終業時の稼働停止候補施設'],['回','L','件','施設']):
 for n,l,col in zip(names,jp,colors):
  d=[a for a in samples if a['scenario']==n]
  ax.plot([int(a['day'])+1 for a in d],[int(a[k]) for a in d],lw=1.8,alpha=.85,label=l,color=col)
 for x in [14.5,28.5,42.5]:ax.axvline(x,color='#999',ls='--',lw=.8)
 ax.axvspan(12.5,18.5,alpha=.11,color='#c45b58')
 ax.set_title(title,fontproperties=font);ax.set_ylabel(unit,fontproperties=font);ax.set_xlabel('世界日',fontproperties=font);ax.grid(alpha=.18);ax.set_xticks([1,7,14,21,28,35,42,49,56])
axes[0,0].legend(prop=font,loc='lower right')
fig.savefig(p/'WORLD135-district-continuous.png',dpi=150)
# Matched W134 independent reset comparison
fig,ax=plt.subplots(figsize=(11,5),layout='constrained')
root=p.parent/'w134-root/regional-district-quota.csv'
if not root.exists():root=next(p.parent.parent.glob('*/w134-root/regional-district-quota.csv'))
from collections import Counter
c=Counter()
for row in csv.DictReader(open(root)):c[row['scenario']]+=int(row['planned_meal_ok'])
n=sorted(c);x=range(len(n))
ax.bar([i-.18 for i in x],[c[i] for i in n],.35,label='14日×4独立（W134）',color='#d4a668')
ax.bar([i+.18 for i in x],[q[i]['meals_ok'] for i in n],.35,label='56日連続（W135）',color='#388f9a')
ax.set_xticks(list(x),[s.split('_')[0] for s in n]);ax.set_ylim(0,480);ax.set_title('同じ地域供給率：再初期化の有無と施設稼働条件の比較',fontproperties=font,fontsize=16);ax.set_ylabel('計画食事の成立回数 / 448',fontproperties=font);ax.legend(prop=font)
for bar in ax.patches:ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+6,str(round(bar.get_height())),ha='center',fontsize=10)
fig.savefig(p/'WORLD135-reset-comparison.png',dpi=150)
fig,axes=plt.subplots(2,2,figsize=(12,8),layout='constrained')
fig.suptitle('WORLD135｜穀物重量と生活供給の条件付き接続（完全食ではない）',fontproperties=font,fontsize=17)
physnames=['PHYSICAL_C_SEPARATE','PHYSICAL_D_DRY_OUTAGE','PHYSICAL_H_RESERVE','PHYSICAL_H_LOCAL_RESERVE']
physjp=['C：通常','D：乾燥・道路停止','H：地域備蓄のみ','H：地域＋街区備蓄']
for ax,k,title,unit,scale in zip(axes.flat,['cereal_ration_ok','depot_cereal_g','tank_l','meal_planned_ok'],['穀物配給成立（400g/人/日）','街区穀物在庫','街区タンク残水','計画食事の成立（穀物とは別）'],['人回','kg','L','回'],[1,1000,1,1]):
 for n,l,col in zip(physnames,physjp,colors):
  d=[a for a in samples if a['scenario']==n]
  ax.plot([int(a['day'])+1 for a in d],[int(a[k])/scale for a in d],lw=1.8,alpha=.85,label=l,color=col)
 for x in [14.5,28.5,42.5]:ax.axvline(x,color='#999',ls='--',lw=.8)
 ax.axvspan(14.5,28.5,alpha=.11,color='#c45b58');ax.set_title(title,fontproperties=font);ax.set_ylabel(unit,fontproperties=font);ax.set_xlabel('世界日',fontproperties=font);ax.grid(alpha=.18);ax.set_xticks([1,7,14,21,28,35,42,49,56])
axes[0,0].legend(prop=font,loc='lower right')
fig.savefig(p/'WORLD135-physical-bridge.png',dpi=150)
