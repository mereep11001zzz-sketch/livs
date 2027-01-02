from pathlib import Path
import json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle
P=Path(__file__).resolve().parent;D=P.parent/'contract/evidence'
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fig,axs=plt.subplots(2,2,figsize=(10,8),dpi=150)
for i,(n,title) in enumerate([('A-cross-uncontrolled19','対照：同じ通路で進路競合'),('A-cross19','局所予測で停止・別方向へ入力')]):
 r=[x for x in map(json.loads,(D/n/'trace.jsonl').read_text().splitlines()) if x['advanced']]
 x=np.array([[x['bodies'][b]['pose'][:3] for b in (2,5)] for x in r])/1000
 ax=axs[0,i]
 for k,c in enumerate(('#237ab9','#eb9b25')):
  ax.plot(x[:,k,0],x[:,k,2],c=c,lw=3,label=['Aya','Ren'][k]); ax.scatter(*x[0,k,[0,2]],marker='x',c=c)
  ax.add_patch(Circle(x[-1,k,[0,2]],.15,facecolor=c,alpha=.85))
 ax.grid(alpha=.2);ax.set_xlim(-1.4,1.4);ax.set_ylim(.65,2.1);ax.set_aspect('equal');ax.set_xlabel('x (m)');ax.set_ylabel('z (m)');ax.set_title(title,fontproperties=f);ax.legend()
 sep=[a['actual_gap_mm']for a in r];t=[a['tick']for a in r]
 ax=axs[1,i];ax.plot(t,sep,color='#237ab9',lw=2);ax.axhline(300,color='#c33333',ls='--',label='2半径の合計')
 for a in r:
  if a['result']=='yield_both':ax.axvspan(a['tick']-1,a['tick'],color='#e8b559',alpha=.25)
 ax.set_ylim(0,2200);ax.grid(alpha=.2);ax.set_xlabel('実物理 tick (60Hz)',fontproperties=f);ax.set_ylabel('身体中心間距離 (mm)',fontproperties=f);ax.legend(prop=f,loc='upper right')
 ax.set_title(f"最小 {min(sep):.1f}mm / 接触通知 {sum(sum(a['pair_contacts'][:2])for a in r)} 回",fontproperties=f)
fig.suptitle('R19 ネイティブ実証｜通路の競合と譲り',fontproperties=f,fontsize=18)
fig.text(.5,.015,'黄色は局所予測による停止。横方向への代替は実行入力で指定し、完全自律経路ではない。',ha='center',fontproperties=f)
fig.tight_layout(rect=[0,.05,1,.92]);fig.savefig(P/'R19-native-crossing.png')
