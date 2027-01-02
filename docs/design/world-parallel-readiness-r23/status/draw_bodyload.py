from pathlib import Path
import csv,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
P=Path(__file__).resolve().parent;D=P.parent/'cpu-physics/results'
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def rows(n):return [{k:float(v)for k,v in r.items()}for r in csv.DictReader((D/(n+'.csv')).open())]
fig,axs=plt.subplots(2,2,figsize=(10,8.6),dpi=145);fig.patch.set_facecolor('#f6f8fc')
names=['known','long_wide','short_light','wider_unreachable'];labels=['旧1.0m・120N','1.4m・140N','0.85m・90N','幅広・140N']
a=axs[0,0];L=[];R=[];B=[]
for n in names:
 r=rows(n)[-1];L.append(r['avg_L']);R.append(r['avg_R']);B.append(r['avg_bench0']+r['avg_bench1'])
i=np.arange(len(names));a.bar(i,L,color='#1479bd',label='左の手');a.bar(i,R,bottom=L,color='#d68f15',label='右の手');a.bar(i,B,bottom=np.array(L)+R,color='#9661b0',label='台')
a.set_xticks(i,labels,fontproperties=f,rotation=18);a.set_ylabel('反力 (N)',fontproperties=f);a.set_title('① 物体寸法・重量・届く位置で変化',fontproperties=f);a.legend(prop=f,ncols=3,fontsize=8)
a=axs[0,1]
for n,c,label in [('long_wide','#1b8c67','正常'),('weak_ground','#cc4d60','左脚の支持不足')]:
 r=rows(n);t=np.array([v['tick']/60 for v in r]);a.plot(t,[v['L_body_q']*1000 for v in r],color=c,lw=2,label=label)
a.set_title('② 左の身体の沈み込み（同じ物体）',fontproperties=f);a.set_xlabel('物理秒',fontproperties=f);a.set_ylabel('身体上下変位 (mm)',fontproperties=f);a.legend(prop=f);a.grid(alpha=.18)
a=axs[1,0]
r1,r2=rows('long_wide')[-1],rows('weak_ground')[-1];vals=[r1,r2];x=np.arange(2);base=[539.55]*2;leg=[v['L_leg_N']-539.55 for v in vals];bump=[v['L_bumper_N']for v in vals]
a.bar(x,leg,color='#218b6a',label='脚の追加反力');a.bar(x,bump,bottom=leg,color='#c15b6a',label='下限補助反力')
a.axhline(49,c='#1479bd',ls='--',label='手への下向き49N');a.set_xticks(x,['正常','脚支持不足'],fontproperties=f);a.set_title('③ 49Nの反作用を何が支えたか',fontproperties=f);a.set_ylabel('自重以外の反力 (N)',fontproperties=f);a.legend(prop=f)
a=axs[1,1];t=np.array([x['tick']/60 for x in rows('long_wide')])
r=rows('long_wide');a.plot(t,[v['L_hand_moment_Nm'] for v in r],c='#1479bd',label='左・手のモーメント');a.plot(t,[v['L_ground_torque_Nm'] for v in r],c='#1479bd',ls='--',label='左・地面側の逆モーメント');a.plot(t,[v['R_hand_moment_Nm'] for v in r],c='#d68f15',label='右・手');a.plot(t,[v['R_ground_torque_Nm'] for v in r],c='#d68f15',ls='--',label='右・地面側');a.set_title('④ 実際の荷重で姿勢にも反作用',fontproperties=f);a.set_ylabel('モーメント (Nm)',fontproperties=f);a.set_xlabel('物理秒',fontproperties=f);a.legend(prop=f,fontsize=7);a.grid(alpha=.18)
fig.suptitle('LIVS R23｜物体から手・身体・床へ荷重が伝わる',fontproperties=f,fontsize=20,y=.98)
fig.text(.5,.024,'実行値・剛体／身体代理。脚支持不足で補助反力が出る場合は、持てても共同成果を認めない。実人体の筋力測定ではない。',ha='center',fontproperties=f,fontsize=10)
fig.tight_layout(rect=[0,.055,1,.94]);fig.savefig(P/'R23-bodyload-comparison.png',bbox_inches='tight')
