from pathlib import Path
import csv, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
P=Path(__file__).resolve().parent;D=P.parent/'cpu-physics/results'
font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def data(n):return [{k:float(v) for k,v in r.items()} for r in csv.DictReader((D/(n+'.csv')).open())]
fig,axes=plt.subplots(2,2,figsize=(10,9),dpi=130)
fig.patch.set_facecolor('#f6f8fc')
def scene(ax,name,title):
 r=data(name)[-1];z=r['z_m'];q=r['theta_rad']
 X=lambda x:.7+(x-.7)*math.cos(q)
 Y=lambda x:z+(x-.7)*math.sin(q)
 ax.set_facecolor('#fff')
 ax.plot([X(0),X(1)],[Y(0),Y(1)],color='#334155',lw=12,solid_capstyle='round',zorder=3)
 ax.scatter([.7],[z],s=45,c='#e34155',zorder=5)
 def arrow(x,F,c,label,below=True):
  if F<.01:return
  end=(X(x),Y(x)-.015)
  start=(X(x),Y(x)-.015-F/240.) if below else (X(x),Y(x)+.30)
  ax.annotate('',end,start,arrowprops=dict(arrowstyle='-|>',lw=3,color=c,mutation_scale=18))
  ax.text(start[0]+.035,start[1]+.02,f'{label} {F:.0f}N',color=c,fontproperties=font,fontsize=9)
 arrow(r['x_left'],r['left_N'],'#1479bd','左')
 arrow(r['x_right'],r['right_N'],'#d68f15','右')
 arrow(0,r['bench0_N'],'#9b59b6','台')
 arrow(1,r['bench1_N'],'#9b59b6','台')
 ax.annotate('',(.7,z+.015),(.7,z+.30),arrowprops=dict(arrowstyle='-|>',lw=2,color='#e34155',mutation_scale=16));ax.text(.72,z+.22,'120 N',color='#e34155',fontsize=10)
 ax.axhline(.4,color='#9b59b6',lw=2,ls='--');ax.text(-.18,.42,'台 0.4 m',color='#9b59b6',fontproperties=font,fontsize=9)
 ax.axhline(1,color='#9aa5b6',lw=1,ls=':')
 ax.set_xlim(-.25,1.25);ax.set_ylim(0,1.42);ax.set_aspect('equal');ax.set_title(title,fontproperties=font,fontsize=13,fontweight='bold')
 ax.set_xticks([0,.5,1]);ax.set_yticks([0,.4,1]);ax.grid(alpha=.12)
scene(axes[0,0],'normal','① 位置と力が合う → 支えられる')
scene(axes[0,1],'swapped','② 同じ総力でも入替 → 台が支える')
scene(axes[1,0],'alternate','③ 別の位置から支える → 成立')
scene(axes[1,1],'withdraw_right','④ 右が離脱 → 傾き、台に荷重')
fig.suptitle('LIVS R21｜同じ物体、異なる荷重分担',fontproperties=font,fontsize=21,y=.98)
fig.text(.5,.03,'実行値：1 m の剛体・120 N。合成反力を各作用点で計算。人体や手指の実測ではない。',ha='center',fontproperties=font,fontsize=11)
fig.tight_layout(rect=[0,.06,1,.94]);fig.savefig(P/'R21-support-comparison.png',bbox_inches='tight')
