from pathlib import Path
import csv,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
P=Path(__file__).resolve().parent;D=P.parent/'cpu-physics/results'
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
r=list(csv.DictReader((D/'late_recovery.csv').open()))
t=np.array([float(x['tick'])/60 for x in r]);v=lambda k:np.array([float(x[k])for x in r])
fig,ax=plt.subplots(3,1,figsize=(8,9),dpi=140,sharex=True)
fig.patch.set_facecolor('#f6f8fc')
for a in ax:
 a.axvline(3,color='#cc8f18',ls='--',lw=2);a.axvline(7,color='#aa5e48',ls=':',lw=2);a.grid(alpha=.2);a.set_xlim(0,11)
ax[0].plot(t,v('z_m'),color='#1767b2',lw=2);ax[0].set_ylabel('重心高さ (m)',fontproperties=f);ax[0].set_ylim(.35,1.06)
ax[0].text(.1,.41,'逆配置・台へ傾く',fontproperties=f,color='#44536a')
ax[0].text(3.1,.41,'左の支持点を移す（指示）',fontproperties=f,color='#b07713')
ax[1].plot(t,v('theta_rad')*180/np.pi,color='#cc4260',lw=2);ax[1].set_ylabel('傾き (度)',fontproperties=f)
ax[1].axhspan(-.02*180/np.pi,.02*180/np.pi,color='#a3ccaa',alpha=.35)
ax[2].plot(t,v('left_N'),label='左',color='#1479bd',lw=1.6);ax[2].plot(t,v('right_N'),label='右',color='#d68f15',lw=1.6);ax[2].plot(t,v('bench0_N')+v('bench1_N'),label='台',color='#9b59b6',lw=1.5)
ax[2].legend(prop=f,ncols=3,loc='upper right');ax[2].set_ylabel('反力 (N・100超は対数)',fontproperties=f);ax[2].set_xlabel('実際の物理時間 (秒)',fontproperties=f)
ax[2].set_yscale('symlog',linthresh=100);ax[2].set_ylim(-5,850);ax[2].set_yticks([0,25,50,100,250,500,800]);ax[2].set_yticklabels(['0','25','50','100','250','500','800']);ax[2].text(.08,690,'台への衝撃ピーク769N（代理値）',fontproperties=f,color='#9b59b6',fontsize=9)
fig.suptitle('R21｜同じ物体を途中から支え直す',fontproperties=f,fontsize=20)
fig.text(.5,.91,'3秒で位置を変更／7秒時点は未安定／11秒で安定 72N＋48N',ha='center',fontproperties=f,fontsize=11)
fig.text(.5,.022,'実行結果・標準32分割。自律的な手指の掴み直しではなく、有限力代理モデル。',ha='center',fontproperties=f,fontsize=10)
fig.tight_layout(rect=[.03,.055,.98,.88]);fig.savefig(P/'R21-support-recovery.png',bbox_inches='tight')
