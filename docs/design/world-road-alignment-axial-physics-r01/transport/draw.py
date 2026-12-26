import json,sys,pathlib,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
p=pathlib.Path(sys.argv[1]);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if pathlib.Path(font).exists():
 font_manager.fontManager.addfont(font);plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
plt.rcParams['axes.unicode_minus']=False
d=json.load(open(p/'endpoint-apron-diagnostics.json'))['rows'];p0=d[0]
fig,ax=plt.subplots(1,2,figsize=(12,5.7),gridspec_kw={'width_ratios':[1.3,1.]})
ax[0].set_title('N27-U02：K4の実セル断面と縦断候補',fontsize=14)
for k,color in [(6,'#026c7a'),(12,'#cc6b25')]:
 q=next(x for x in p0['approach'] if x['grade_limit_pct']==k)
 x=np.array(q['distance_along_km']); y=q['native_height_m']; y2=q['linear_profile_height_m']
 ax[0].plot(x,y,'o-',markersize=2.7,color=color,alpha=.55,label=f'{k}%候補 経路上の地表')
 ax[0].plot(x,y2,'--',lw=2.2,color=color,label=f'{k}%上限 数学縦断')
ax[0].scatter([0],[p0['unchanged_height_m']],s=75,marker='D',c='#111a35',zorder=9,label='旧拠点ID・標高固定')
ax[0].set_xlabel('経路距離 [km]');ax[0].set_ylabel('セル中心標高 [m]');ax[0].grid(alpha=.2);ax[0].legend(fontsize=9)
labels=[r['hub_id'] for r in d];x=np.arange(len(d));a=[]
for G in [6,12]:
 for B in [0,200]:
  a.append([next(v['min_hypothetical_hub_height_delta_m'] for v in r['altitude_sensitivity'] if v['grade_limit_pct']==G and v['neighbor_profile_offset_bound_m']==B) for r in d])
for i,(v,lab,c) in enumerate(zip(a,['6% 地表','6% ±200m感度','12% 地表','12% ±200m感度'],['#026c7a','#87b7bd','#cc6b25','#f0c397'])):
 bars=ax[1].bar(x+(i-1.5)*.19,v,.185,label=lab,color=c)
 ax[1].bar_label(bars,fmt='%.0f',fontsize=8,padding=2)
ax[1].set_title('1辺目を満たす仮想拠点標高差',fontsize=14);ax[1].set_xticks(x,labels,rotation=15);ax[1].set_ylabel('現在の拠点標高からの差 [m]');ax[1].legend(fontsize=8,loc='upper center',ncol=2);ax[1].grid(axis='y',alpha=.2);ax[1].set_ylim(0,max(max(v) for v in a)*1.35)
fig.suptitle('WORLD119｜旧拠点を保持した場合の局所交通ボトルネック',fontsize=17,fontweight='bold')
fig.subplots_adjust(left=.07,right=.98,top=.83,bottom=.2,wspace=.30)
fig.text(.5,.025,'地表＝K4候補の粗格子。6/12%は比較閾値。数学縦断は実道路・トンネル・盛土の設計ではない。',ha='center',fontsize=11)
fig.savefig(p/'LIVS-W119-endpoint-apron.png',dpi=170)
