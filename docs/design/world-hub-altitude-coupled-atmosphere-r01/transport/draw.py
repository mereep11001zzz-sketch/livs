import json,pathlib,sys,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
p=pathlib.Path(sys.argv[1]);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if pathlib.Path(font).exists():font_manager.fontManager.addfont(font);plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
plt.rcParams['axes.unicode_minus']=False
q=json.load(open(p/'comparison-summary.json'))['variants'];keys=['K5','H1','H2','Hmix','Hstrict'];x=np.arange(5)
fig,axes=plt.subplots(1,3,figsize=(15,5.5),gridspec_kw={'width_ratios':[1.2,1.1,1.]})
ax=axes[0];bottom=np.zeros(5)
for key,label,color in [('same_owner_6pct_exit','6%以下出口あり','#288a76'),('same_owner_12pct_only','12%以下のみ','#e9b04f'),('same_owner_all_exits_over12pct','同領域全出口>12%','#b64d59'),('no_adjacent_land','陸隣接なし','#b8bccb')]:
 a=np.array([q[k]['summary']['screening_classes'].get(key,0) for k in keys]);ax.bar(x,a,bottom=bottom,color=color,label=label)
 for j,n in enumerate(a):
  if n>=12:ax.text(j,bottom[j]+n/2,str(n),ha='center',va='center',color='white' if color!='#e9b04f' else '#2c2520',fontsize=10)
 bottom+=a
ax.set_title('397拠点の同領域内・第一辺');ax.set_xticks(x,keys);ax.set_ylabel('拠点数');ax.set_ylim(0,460);ax.legend(fontsize=8,loc='upper center',ncol=2);ax.grid(axis='y',alpha=.15)
ax=axes[1];a=[q[k]['summary']['all_land_edges_over_2p5_3_6_12'][2] for k in keys];b=[q[k]['summary']['all_land_edges_over_2p5_3_6_12'][3] for k in keys]
for i,(values,label,c) in enumerate([(a,'6%超','#d1a04b'),(b,'12%超','#ab4150')]):
 bar=ax.bar(x+(i-.5)*.32,values,.32,label=label,color=c);ax.bar_label(bar,fontsize=8,padding=1)
ax.set_title('全1,828区間の勾配超過');ax.set_xticks(x,keys);ax.set_ylabel('陸辺訪問数（重複あり）');ax.set_ylim(0,2600);ax.legend();ax.grid(axis='y',alpha=.15)
ax=axes[2];a=[len(q[k]['changed_altitude_hubs']) for k in keys];b=[q[k]['summary']['facility_checks']['selected_airports_3x3_relief_gt150m'] for k in keys]
for i,(values,label,c) in enumerate([(a,'標高変更拠点候補','#497ba8'),(b,'選定空港の起伏>150m','#ad8872')]):
 bar=ax.bar(x+(i-.5)*.32,values,.32,label=label,color=c);ax.bar_label(bar,fontsize=8,padding=1)
ax.set_title('局所変更と施設参考');ax.set_xticks(x,keys);ax.set_ylabel('件数');ax.set_ylim(0,130);ax.legend(fontsize=8);ax.grid(axis='y',alpha=.15)
fig.suptitle('WORLD120｜拠点標高・地形修正の同条件比較',fontsize=18,fontweight='bold')
fig.text(.5,.025,'水平位置・ID、陸海・領域は全条件で固定。粗格子勾配・施設立地参考であり、実道路・航空施設の合格ではない。',ha='center',fontsize=11)
fig.subplots_adjust(top=.81,bottom=.15,left=.06,right=.98,wspace=.34)
fig.savefig(p/'LIVS-WORLD120-transport-comparison.png',dpi=170)
