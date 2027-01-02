from pathlib import Path
import csv,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
P=Path(__file__).resolve().parent;f=fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
q=[r for r in csv.DictReader((P.parent/'cpu-physics/results/pose.csv').open()) if r['phase']=='continuous']
fig,axs=plt.subplots(2,1,figsize=(10,8.8));fig.patch.set_facecolor('#121e30')
for a in axs:
 a.set_facecolor('#182942');a.tick_params(colors='#d2e3f0');a.grid(alpha=.2)
 for sp in a.spines.values():sp.set_color('#58718d')
def series(n,b):return [r for r in q if r['case']==n and r['body']==str(b)]
a=axs[0]
for n,col,label in [('allowed','#7dd3fc','同じ身体代理：移動→接触'),('denied','#fca5a5','到着後に入力なし'),('wrong-location','#fbbf24','違う位置からの入力')]:
 r=series(n,0);a.plot([float(x['x_mm']) for x in r],[float(x['z_mm']) for x in r],lw=2.5,color=col,label=label)
r=series('allowed',1);a.plot([float(x['x_mm']) for x in r],[float(x['z_mm']) for x in r],lw=2.5,ls='--',color='#a7f3d0',label='同じ家具の移動')
a.scatter([-1000,500,500],[1100,1100,1600],c=['white','#7dd3fc','#a7f3d0'],s=45,zorder=5)
a.set_xlabel('X (mm)',fontproperties=f,color='white');a.set_ylabel('Z (mm)',fontproperties=f,color='white');a.set_title('R16 実Jolt｜同じ簡易身体で移動し、家具に接触',fontproperties=f,color='white',fontsize=17);a.legend(prop=f,facecolor='#182942',labelcolor='white',fontsize=10)
a=axs[1]
for n,col,label in [('allowed','#7dd3fc','許可後の入力'),('denied','#fca5a5','到着後に入力なし'),('static','#d1d5db','固定家具'),('wrong-location','#fbbf24','違う位置からの入力'),('interrupted','#a7f3d0','途中停止→入力再開'),('interrupted-denied','#c084fc','途中停止のみ')]:
 r=series(n,1);z=float(r[0]['z_mm']);a.plot([int(x['tick'])/60 for x in r],[float(x['z_mm'])-z for x in r],lw=2,color=col,label=label)
a.axhline(100,ls=':',color='white',label='診断100mm比較線');a.axvspan(0,224/60,color='#7dd3fc',alpha=.07);a.axvspan(261/60,380/60,color='#a7f3d0',alpha=.10)
a.set_ylabel('家具の変位 (mm)',fontproperties=f,color='white');a.set_xlabel('物理実時間 (秒)',fontproperties=f,color='white');a.legend(prop=f,facecolor='#182942',labelcolor='white',loc='upper left',ncol=2)
fig.text(.06,.016,'全条件同じ初期位置、有限力のみ。実人体・権限判断ではなく物理の独立対照。',fontproperties=f,color='#b7c8de',fontsize=11)
fig.tight_layout(rect=[0,.04,1,1]);fig.savefig(P/'R16-physical-contact.png',dpi=140,facecolor=fig.get_facecolor())
