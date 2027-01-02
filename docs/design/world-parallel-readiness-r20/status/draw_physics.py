from pathlib import Path
from collections import defaultdict
import csv,json,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
from matplotlib.font_manager import FontProperties
P=Path(__file__).resolve().parent;D=P.parent/'cpu-physics/results';f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
data=defaultdict(lambda:defaultdict(list))
for r in csv.DictReader((D/'controls.csv').open()):
 if r['phase']=='continuous':data[r['case']][int(r['body'])].append(r)
m=json.loads((D/'CONTROL-RESULT.json').read_text())['metrics']
fig,ax=plt.subplots(2,2,figsize=(11,8.5),dpi=150)
def scene(a,n,t,title):
 for b,color in enumerate(['#267cad','#e6a23c','#69a577','#929292']):
  q=np.array([[float(r['x_mm']),float(r['z_mm'])]for r in data[n][b]])/1000
  a.plot(*q.T,color=color,lw=2,alpha=.6)
  p=q[min(t,len(q)-1)]
  if b<2:a.add_patch(Circle(p,.15,color=color));a.text(*p+np.array([0,.23]),['Aya','Ren'][b],ha='center',color=color)
  else:a.add_patch(Rectangle(p-.25,.5,.5,color=color,alpha=.8));a.text(*p+np.array([0,.34]),['A','B'][b-2],ha='center',color=color)
 a.set_aspect('equal');a.set_xlim(-1.35,2.95);a.set_ylim(-1.4,1.6);a.set_title(title,fontproperties=f);a.grid(alpha=.18);a.set_xlabel('x (m)');a.set_ylabel('z (m)')
scene(ax[0,0],'co_both',180,'同じ物体へ2人が同時に作用')
scene(ax[0,1],'handoff_drive',900,'交代後、本人が新しく作用')
a=ax[1,0];ns=['co_none','co_aya_only','co_ren_only','co_both'];a.bar(range(4),[m[n]['displacements_mm'][2]for n in ns],color=['#aaa','#267cad','#e6a23c','#69a577'])
a.set_xticks(range(4),['無操作','Ayaのみ','Renのみ','2人'],fontproperties=f);a.set_ylabel('Aの移動量 (mm)',fontproperties=f);a.set_title('同じ物体の変化は1つ、操作は2人分',fontproperties=f)
a=ax[1,1];base=851
for n,c,label in [('handoff_drive','#267cad','Renが操作'),('handoff_no_drive','#e6a23c','近づくだけ')]:
 q=np.array([[float(r['x_mm']),float(r['z_mm'])]for r in data[n][2]])
 a.plot(range(base,len(q)),np.linalg.norm(q[base:]-q[base],axis=1),c=c,lw=3,label=label)
a.set_title('交代開始時の実測位置から測る',fontproperties=f);a.set_ylabel('Aの新たな移動量 (mm)',fontproperties=f);a.set_xlabel('物理 tick (60Hz)',fontproperties=f);a.legend(prop=f);a.grid(alpha=.2)
fig.suptitle('LIVS R20｜共同作用と交代使用の実物理比較',fontproperties=f,fontsize=19)
fig.text(.5,.018,'有限力カプセルと箱の入力対照。使用権・同意・本人の判断はネイティブ別試験。',ha='center',fontproperties=f)
fig.tight_layout(rect=[0,.05,1,.93]);fig.savefig(P/'R20-physical-handoff.png')
