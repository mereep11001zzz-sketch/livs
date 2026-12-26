import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import json,pathlib,sys,numpy as np
o=pathlib.Path(sys.argv[1]);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if pathlib.Path(font).exists():font_manager.fontManager.addfont(font);plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
plt.rcParams['axes.unicode_minus']=False
q=json.load(open(o/'comparison-summary.json'));d=q['comparisons'];ks=['K5-fixed','K5-local','Hstrict-fixed','Hstrict-local','Hstrict-target10'];lab=['K5固定','K5局地50','Hstrict固定','Hstrict局地50','Hstrict局地10'];x=np.arange(5)
fig,axes=plt.subplots(1,3,figsize=(15.4,5.6),gridspec_kw={'width_ratios':[1.2,1.1,1]})
ax=axes[0]
for i,(f,l,c) in enumerate([('port','岸候補 /191','#226d83'),('airport','空港候補 /351','#d4a34d'),('rail_station','駅候補 /281','#7a9e75')]):
 v=[d[k]['facility_counts'][f]['alternatives_by_range_grade']['40km_6pct'] for k in ks];b=ax.bar(x+(i-1)*.23,v,.22,color=c,label=l);ax.bar_label(b,fontsize=7,padding=1)
ax.set_title('40km・地表6%以内の施設点');ax.set_xticks(x,lab,rotation=25,ha='right');ax.set_ylim(0,400);ax.set_ylabel('候補点数');ax.legend(fontsize=8,ncol=2);ax.grid(axis='y',alpha=.2)
ax=axes[1];ks2=['K5-local','Hstrict-local','Hstrict-target10'];x2=np.arange(3);l2=['K5局地50','Hstrict局地50','Hstrict局地10']
a=[d[k]['relocated_service_sites_with_historic_access_6pct'] for k in ks2];b=[d[k]['relocated_service_sites_with_historic_access_12pct'] for k in ks2];c=[d[k]['service_sites_different_from_historic_cell'] for k in ks2]
for i,(v,l,col) in enumerate([(c,'局地候補数','#aeb3be'),(b,'旧中心と12%内','#e0ab64'),(a,'旧中心と6%内','#217e71')]):
 bar=ax.bar(x2+(i-1)*.24,v,.23,color=col,label=l);ax.bar_label(bar,fontsize=9,padding=2)
ax.set_title('歴史中心と候補地点の接続');ax.set_xticks(x2,l2,rotation=18,ha='right');ax.set_ylim(0,62);ax.set_ylabel('拠点数');ax.legend(fontsize=8);ax.grid(axis='y',alpha=.2)
ax=axes[2];p=q['pilot_summary'];l3=['K5局地50','Hstrict局地50','Hstrict局地10'];a=[sum(r['service_path_6_12'][0] for r in p[k]) for k in ('K5','Hstrict','Hstrict-target10')];b=[sum(r['full_historic_link_6_12'][0] for r in p[k]) for k in ('K5','Hstrict','Hstrict-target10')]
for i,(v,l,c) in enumerate([(a,'候補点どうし6%','#8bb7cc'),(b,'歴史中心込み6%','#305c76')]):
 bar=ax.bar(x2+(i-.5)*.32,v,.31,color=c,label=l);ax.bar_label(bar,fontsize=10,padding=2)
ax.set_title('旧7道路：局地点と旧中心');ax.set_xticks(x2,l3,rotation=18,ha='right');ax.set_ylabel('候補接続数');ax.set_ylim(0,9);ax.legend(fontsize=8);ax.grid(axis='y',alpha=.2)
fig.suptitle('WORLD121｜局地施設を増やすだけでは旧都市接続は成立しない',fontsize=18,fontweight='bold')
fig.text(.5,.025,'歴史ID・人口・国域を固定。粗格子の候補施設・経路であり、実港湾・線路・空港の合格ではない。',ha='center',fontsize=11)
fig.subplots_adjust(top=.81,bottom=.23,left=.055,right=.98,wspace=.36)
fig.savefig(o/'LIVS-WORLD121-facility-comparison.png',dpi=170)
