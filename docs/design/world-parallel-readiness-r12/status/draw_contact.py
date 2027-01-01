from pathlib import Path
import csv,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent
font=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
rows=[r for r in csv.DictReader((P.parent/'cpu-physics/results/pose.csv').open()) if r['phase']=='continuous' and r['profile']=='0']
fig,axs=plt.subplots(2,1,figsize=(10,7.4),sharex=True);fig.patch.set_facecolor('#121e30')
for ax in axs:
 ax.set_facecolor('#182942');ax.grid(alpha=.18);ax.tick_params(colors='#c4d5e9')
 for s in ax.spines.values():s.set_color('#58718d')
for m,b,label,color,ls in [(0,0,'代理：家具に接触','#7dd3fc','-'),(0,1,'移動家具','#fbbf24','-'),(1,0,'代理：家具なし対照','#a9b8cd','--'),(2,0,'代理：固定家具対照','#f9a8d4',':')]:
 q=[r for r in rows if int(r['mode'])==m and int(r['body'])==b and int(r['tick'])<=280]
 t=[int(r['tick'])/60 for r in q]
 axs[0].plot(t,[float(r['x_mm'])-float(q[0]['x_mm']) for r in q],ls,label=label,color=color,linewidth=2)
 axs[1].plot(t,[float(r['vx_mm_s']) for r in q],ls,color=color,linewidth=2)
for ax in axs:
 ax.axvline(10/60,color='#9f7aea',alpha=.7)
 ax.axvspan(0,2,color='#28a47e',alpha=.10);ax.axvspan(2.5,3.5,color='#de9c43',alpha=.13)
axs[0].set_title('R12 実Jolt｜入力 → 家具の移動 → 反力 → 停止・後退',fontproperties=font,color='white',fontsize=17)
axs[0].set_ylabel('始点からの位置 (mm)',fontproperties=font,color='white')
axs[0].legend(prop=font,facecolor='#182942',labelcolor='white',edgecolor='#58718d',loc='upper left')
axs[0].annotate('家具 +530mm',xy=(3.7,530),xytext=(3,710),color='#fbbf24',fontproperties=font,arrowprops={'arrowstyle':'->','color':'#fbbf24'})
axs[1].set_ylabel('水平速度 (mm/s)',fontproperties=font,color='white');axs[1].set_xlabel('物理実時間 (秒) ｜緑：前進入力　橙：後退入力',fontproperties=font,color='white')
fig.text(.045,.015,'60kg直立代理・12kg家具。入力は希望速度、実移動は有限力と摩擦の結果。実人体モデルではない。',fontproperties=font,color='#b7c8de',fontsize=11)
fig.tight_layout(rect=[0,.04,1,1]);fig.savefig(P/'R12-physical-contact.png',dpi=140,facecolor=fig.get_facecolor())
