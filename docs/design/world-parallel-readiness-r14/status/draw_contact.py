from pathlib import Path
import csv,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent
font=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
q=[r for r in csv.DictReader((P.parent/'cpu-physics/results/pose.csv').open()) if r['phase']=='continuous']
fig,axs=plt.subplots(2,1,figsize=(10,7.8),sharex=True);fig.patch.set_facecolor('#121e30')
for a in axs:
 a.set_facecolor('#182942');a.grid(alpha=.15);a.tick_params(colors='#d2e3f0')
 for sp in a.spines.values():sp.set_color('#58718d')
cases=[('D-paused','#fca5a5','停止を継続'),('D-resumed','#7dd3fc','停止後に操作を再開'),('uninterrupted','#fbbf24','連続操作対照')]
for name,col,label in cases:
 for b,a in [(0,axs[0]),(1,axs[1])]:
  rr=[r for r in q if r['case']==name and int(r['body'])==b and int(r['tick'])<=600]
  a.plot([int(r['tick'])/60 for r in rr],[float(r['z_mm']) for r in rr],color=col,label=label,lw=2.3)
axs[0].axhspan(1400-325.1,1400+325.1,color='#f7a373',alpha=.13,label='目標の保守的占有範囲')
axs[1].axhspan(1400-425.1,1400+425.1,color='#f7a373',alpha=.13,label='目標の保守的占有範囲')
for a,y in zip(axs,['身体代理中心 z (mm)','家具中心 z (mm)']):
 a.axhline(1400,color='white',linestyle='--',alpha=.7);a.axvspan(120/60,240/60,color='#94a3b8',alpha=.1)
 a.axvline(240/60,color='#7dd3fc',ls=':',alpha=.8);a.set_ylabel(y,fontproperties=font,color='white');a.legend(prop=font,facecolor='#182942',labelcolor='white',edgecolor='#58718d',loc='upper left')
axs[0].set_title('R14 実Jolt｜いったん止まり、同じ物理状態から操作を再開',fontproperties=font,color='white',fontsize=17)
axs[1].set_xlabel('物理実時間 (秒) ｜ 灰色帯：休止（連続操作対照を除く）',fontproperties=font,color='white')
fig.text(.07,.016,'停止と再開は同一初期状態・240 tickまで同じ履歴。物理的な通行条件の違いを実測。',fontproperties=font,color='#b7c8de',fontsize=11)
fig.tight_layout(rect=[0,.04,1,1]);fig.savefig(P/'R14-physical-contact.png',dpi=140,facecolor=fig.get_facecolor())
