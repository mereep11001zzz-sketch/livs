from pathlib import Path
import csv,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent
font=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
q=[r for r in csv.DictReader((P.parent/'cpu-physics/results/pose.csv').open()) if r['phase']=='continuous' and r['body']=='1']
fig,axs=plt.subplots(2,1,figsize=(10,8.6),sharex=True);fig.patch.set_facecolor('#121e30')
for a in axs:
 a.set_facecolor('#182942');a.grid(alpha=.15);a.tick_params(colors='#d2e3f0')
 for sp in a.spines.values():sp.set_color('#58718d')
cases=[('allowed','#7dd3fc','許可された1回の入力'),('denied','#fca5a5','権限なし・入力なし'),('regrant','#a7f3d0','再付与後に入力'),('stationary','#d1d5db','固定家具対照'),('duplicate-input-negative','#fbbf24','二重入力の負例'),('interrupted','#7dd3fc','途中停止後に入力再開'),('interrupted-no-regrant','#fca5a5','停止したまま')]
for i,(name,col,label) in enumerate(cases):
 a=axs[0 if i<5 else 1];rr=[r for r in q if r['case']==name];start=float(rr[0]['z_mm'])
 a.plot([int(r['tick'])/60 for r in rr],[float(r['z_mm'])-start for r in rr],color=col,label=label,lw=2)
for a in axs:
 a.axhline(100,color='white',ls='--',alpha=.7,label='物体変位100mmの比較線')
 a.set_ylabel('家具中心の変位 (mm)',fontproperties=font,color='white');a.legend(prop=font,facecolor='#182942',labelcolor='white',edgecolor='#58718d',loc='upper left')
axs[0].set_title('R15 実Jolt｜許可・再付与・二重操作を区別する物理対照',fontproperties=font,color='white',fontsize=17)
axs[1].set_xlabel('物理実時間 (秒)',fontproperties=font,color='white')
fig.text(.07,.016,'同一初期条件で有限力を比較。停止時は慣性を保持。権限・結果確定は別のエンジン判定。',fontproperties=font,color='#b7c8de',fontsize=11)
fig.tight_layout(rect=[0,.04,1,1]);fig.savefig(P/'R15-physical-contact.png',dpi=140,facecolor=fig.get_facecolor())
