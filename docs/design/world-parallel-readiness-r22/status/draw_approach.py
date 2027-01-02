from pathlib import Path
import csv,numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
from matplotlib.font_manager import FontProperties
P=Path(__file__).resolve().parent;D=P.parent/'cpu-physics/results'
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
def rows(n):return [{k:float(v) for k,v in r.items()} for r in csv.DictReader((D/(n+'.csv')).open())]
fig,ax=plt.subplots(2,2,figsize=(10,8.6),dpi=145)
fig.patch.set_facecolor('#f6f8fc')
def scene(a,n,title):
 r=rows(n);a.plot([0,1],[0,0],c='#35455c',lw=9,solid_capstyle='round')
 for x in (.15,.95):a.scatter([x],[0],c='#ea9936',s=60,zorder=4);a.plot([x,x],[0,-.35],c='#a0aaba',ls=':')
 if n!='heldout_open':a.add_patch(Rectangle((-.28,-.78),.18,.07,color='#cd5264',alpha=.8));a.text(-.24,-.83,'障害物',fontproperties=f,color='#a32b41',fontsize=9)
 for q,c in [('L','#1977bb'),('R','#d18b24')]:
  t=np.array([[v[q+'_feet_x'],v[q+'_feet_z']]for v in r]);a.plot(*t.T,lw=2.3,color=c);a.add_patch(Circle(t[-1],.15,facecolor=c,alpha=.23,edgecolor=c,lw=2));h=(r[-1][q+'_hand_x'],r[-1][q+'_hand_z']);a.scatter(*h,c=c,s=25);a.plot([t[-1,0],h[0]],[t[-1,1],h[1]],lw=2,ls='--',c=c)
 a.set_aspect('equal');a.set_xlim(-.75,1.75);a.set_ylim(-1.03,.23);a.grid(alpha=.15);a.set_title(title,fontproperties=f,fontsize=12)
 l,rn,b0,b1=[r[-1][k]for k in ('avg_L','avg_R','avg_bench0','avg_bench1')]
 a.text(.02,.93,f'左 {l:.1f}N / 右 {rn:.1f}N / 台 {b0+b1:.1f}N',transform=a.transAxes,fontproperties=f,fontsize=10,bbox=dict(facecolor='white',alpha=.9,edgecolor='none'))
scene(ax[0,0],'heldout_open','① 開放経路：接触・支持成立')
scene(ax[0,1],'heldout_blocked_direct','② 同じ終点：直接経路が遮られる')
scene(ax[1,0],'heldout_detour_commanded','③ 指示した迂回経路：支持成立')
a=ax[1,1]
for n,c,label in [('heldout_open','#1977bb','開放'),('heldout_blocked_direct','#cd5264','直接遮断'),('heldout_detour_commanded','#20946b','迂回（指示）')]:
 r=rows(n);a.plot([x['tick']/60 for x in r],[x['com_y'] for x in r],c=c,lw=2,label=label)
a.axhline(.72,c='#a28ebd',ls='--',lw=1.5);a.set_title('④ 同じ物体の重心高さ',fontproperties=f);a.set_ylabel('高さ (m)',fontproperties=f);a.set_xlabel('物理時間 (秒)',fontproperties=f);a.grid(alpha=.2);a.legend(prop=f)
fig.suptitle('LIVS R22｜移動 → 手の到達 → 荷重支持',fontproperties=f,fontsize=21,y=.98)
fig.text(.5,.026,'実行値・代理身体及び剛体。同じ物体・終点・力の上限。迂回図は指示対照であり、自律判断は別途検証。',ha='center',fontproperties=f,fontsize=10)
fig.tight_layout(rect=[0,.055,1,.94]);fig.savefig(P/'R22-approach-control.png',bbox_inches='tight')
