import pathlib,json,sys,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Rectangle
from matplotlib.font_manager import FontProperties
J=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
D=pathlib.Path(__file__).parent.parent/'body';case=sys.argv[1] if len(sys.argv)>1 else 'unload';fig,axes=plt.subplots(4,1,figsize=(10,10),sharex=True)
for n in (120,240,480):
 f=D/f'R20-{case}-{n}.json'
 if not f.exists():continue
 r=json.load(open(f));t=0;T=[];hh=[]
 for ph in r['phases']:
  dt=ph['duration_s']/n;T.extend(t+dt*np.arange(1,1+len(ph['history'])));hh+=ph['history'];t+=ph['duration_s']
 edge=r['edge_target'];upper=[i for i in range(4) if i not in edge];axes[0].plot(T,[h['q'][13] for h in hh],label=str(n));axes[1].plot(T,[min(h['actual_corner_gaps_m'][i] for i in edge)*1000 for h in hh],label=str(n));axes[2].plot(T,[min(h['actual_corner_gaps_m'][i] for i in upper)*1000 for h in hh],label=str(n))
 axes[3].plot(T,[h['corner_forces'][8+edge[0]][1] for h in hh],label=str(n)+' edge A')
 axes[3].plot(T,[h['corner_forces'][8+edge[1]][1] for h in hh],ls='--',label=str(n)+' edge B')
for a,l in zip(axes,['手首角度 (rad)','下側縁のすき間 (mm)','上側縁のすき間 (mm)','各接触点の反力 (N)']):
 a.grid(alpha=.2);a.set_ylabel(l,fontproperties=J);a.legend(fontsize=8)
axes[-1].set_xlabel('物理時間 (秒)',fontproperties=J);fig.suptitle('R20｜傾斜した掌の2隅接触・時間分割比較（縮約模型）',fontproperties=J);fig.tight_layout();fig.savefig(pathlib.Path(__file__).parent/'R20-body-review.png',dpi=150)
# Plot actual geometry and reaction arrows.
p=D/f'R20-{case}-480.json'
if not p.exists():p=D/f'R20-{case}-120.json'
r=json.load(open(p));hold=next(x for x in r['phases'] if x['name']=='hold');h=hold['history'][-1];q=np.array(h['q']);sh=q[:2]+[0,.34];a,b=q[9:11];el=sh+.18*np.array([np.sin(a),-np.cos(a)]);wr=el+.18*np.array([np.sin(a+b),-np.cos(a+b)]);c,s=np.cos(q[13]),np.sin(q[13]);R=np.array([[c,-s],[s,c]]);p=wr+np.array([.025,0])@R.T;vs=p+np.array([[-.035,-.02],[.035,-.02],[.035,.02],[-.035,.02]])@R.T
fig,ax=plt.subplots(figsize=(7,6));ax.plot([q[0],sh[0]],[q[1],sh[1]],'o-',lw=6,color='#82929f');ax.plot([sh[0],el[0],wr[0]],[sh[1],el[1],wr[1]],'o-',lw=5,color='#176b9c');ax.add_patch(Polygon(vs,closed=True,facecolor='#ffa847',edgecolor='#996600'));ax.add_patch(Rectangle((.7,.665),.8,.035,facecolor='#aa9172'))
P=np.array(h['corner_points'])[8:];F=np.array(h['corner_forces'])[8:]
for j in range(4):
 ax.plot(P[j,0],P[j,1],'o',color='#b22323' if F[j,1]>.01 else '#444444');ax.arrow(P[j,0],P[j,1],F[j,0]*.004,F[j,1]*.004,width=.001,head_width=.004,color='#b22323',length_includes_head=True)
ax.set_xlim(.60,.87);ax.set_ylim(.55,.94);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(f"R20 {r['n']}分割｜傾斜掌の実計算\n角度 {q[13]:.4f} rad / 下側2隅 各4.001N",fontproperties=J,fontsize=13);ax.set_xlabel('x (m)');ax.set_ylabel('y (m)');fig.tight_layout();fig.savefig(pathlib.Path(__file__).parent/'R20-body-pose.png',dpi=150)
