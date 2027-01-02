"""Visualization of actual command-only Jolt traces (not in-game rendering)."""
import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle,Rectangle
import numpy as np
P=Path(__file__).resolve().parent;S=P.parent/'cpu-physics/results'
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
d={}
for r in csv.DictReader((S/'controls.csv').open()):
 if r['phase']=='continuous':
  d.setdefault(r['case'],{}).setdefault(int(r['body']),[]).append(r)
m=json.loads((S/'CONTROL-RESULT.json').read_text())['metrics']
fig,axs=plt.subplots(2,2,figsize=(11,10),dpi=150)
for ax,n,title,t in [(axs[0,0],'parallel','同じ寸法の別物体・同時利用',160),(axs[0,1],'aya_only','対照：片方のみ動作',160),(axs[1,0],'crossing_unguarded','交差：譲りなし、接触あり',130),(axs[1,1],'crossing_yield','交差：譲りあり、接触なし',220)]:
 for b,color in enumerate(['#30a7ee','#ef9f32','#2166a4','#ad6b20']):
  a=d[n][b];xz=np.array([[float(r['x_mm']),float(r['z_mm'])]for r in a])/1000
  ax.plot(*xz.T,c=color,alpha=.45,lw=2,ls='--' if b>1 else '-')
  x,z=xz[min(t,len(a)-1)]
  if b<2:ax.add_patch(Circle((x,z),.15,color=color,alpha=.9));ax.text(x,z+.24,['Aya','Ren'][b],color=color,ha='center')
  else:ax.add_patch(Rectangle((x-.25,z-.25),.5,.5,color=color,alpha=.8));ax.text(x,z+.32,['A','B'][b-2],color=color,ha='center')
  ax.scatter(*xz[0],c=color,marker='x');ax.scatter(*xz[-1],c=color,marker='o',s=12)
 ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_xlim(-1.4,3.55);ax.set_ylim(-1.5,1.75)
 ax.set_title(title,fontproperties=f,fontsize=14)
 ax.set_xlabel('x (m)');ax.set_ylabel('z (m)')
 g=m[n]
 extra= f"最小身体間隔 {g['min_actor_clearance_mm']:.1f} mm"
 if n=='parallel':extra=f"接触＋操作力の重複 {g['overlap_contact_and_drive_ticks']} tick"
 elif 'crossing' in n:extra+=f" / 接触 {g['pair_contacts']['ar']} 回"
 ax.text(.02,-.22,extra,transform=ax.transAxes,fontproperties=f,fontsize=11)
fig.suptitle('LIVS R19｜CPU物理の比較（実測軌跡・縮約模型）',fontproperties=f,fontsize=20,y=.985)
fig.text(.5,.014,'同一寸法だけでは同一設計IDを証明しない。使用権・行為結果・自律判断は別のネイティブ試験。',ha='center',fontproperties=f,fontsize=11)
fig.subplots_adjust(top=.92,bottom=.09,hspace=.48,wspace=.26)
fig.savefig(P/'R19-physical-contact.png',bbox_inches='tight');plt.close(fig)
