from pathlib import Path
import csv,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent
font=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
q=[r for r in csv.DictReader((P.parent/'cpu-physics/results/native-pose.csv').open()) if r['phase']=='continuous']
fig,axs=plt.subplots(2,1,figsize=(10,7.8),sharex=True);fig.patch.set_facecolor('#121e30')
for a in axs:
 a.set_facecolor('#182942');a.grid(alpha=.15);a.tick_params(colors='#d2e3f0')
 for sp in a.spines.values():sp.set_color('#58718d')
colors={120:'#fca5a5',260:'#fbbf24',270:'#7dd3fc'}
for dur in (120,260,270):
 for b,a in [(0,axs[0]),(1,axs[1])]:
  rr=[r for r in q if int(r['duration'])==dur and int(r['body'])==b]
  a.plot([int(r['tick'])/60 for r in rr],[float(r['z_mm']) for r in rr],color=colors[dur],label=f'{dur} tick 入力',lw=2.3)
axs[0].axhspan(1400-325.1,1400+325.1,color='#f7a373',alpha=.13,label='目標の保守的占有範囲')
axs[1].axhspan(1400-425.1,1400+425.1,color='#f7a373',alpha=.13,label='目標の保守的占有範囲')
for a,y in zip(axs,['身体代理中心 z (mm)','家具中心 z (mm)']):
 a.axhline(1400,color='white',linestyle='--',alpha=.7);a.set_ylabel(y,fontproperties=font,color='white');a.legend(prop=font,facecolor='#182942',labelcolor='white',edgecolor='#58718d',loc='upper left')
axs[0].set_title('R13 実Jolt｜同じ初期配置・操作時間で通行条件が変わる',fontproperties=font,color='white',fontsize=17)
axs[1].set_xlabel('物理実時間 (秒)　｜　白点線：目標 z=1400mm',fontproperties=font,color='white')
fig.text(.07,.016,'120：家具が目標を遮る　260：代理の保守半径が残る　270：両方の中心が安全側に移動。',fontproperties=font,color='#b7c8de',fontsize=11)
fig.tight_layout(rect=[0,.04,1,1]);fig.savefig(P/'R13-physical-contact.png',dpi=140,facecolor=fig.get_facecolor())
