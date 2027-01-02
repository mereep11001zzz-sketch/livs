import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Rectangle
import sys
from matplotlib.font_manager import FontProperties
f=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
case=sys.argv[1] if len(sys.argv)>1 else 'selected';n=int(sys.argv[2]) if len(sys.argv)>2 else 120
D=pathlib.Path(__file__).parent.parent/'body';r=json.load(open(D/f'R19-{case}-{n}.json'));pick=[r['phases'][0]['history'][-1],r['phases'][1]['history'][-1],next(p for p in r['phases'] if p['name']=='hold')['history'][-1],r['phases'][-1]['history'][-1]]
fig,axes=plt.subplots(1,4,figsize=(12,4.1),sharey=True)
for ax,h,label in zip(axes,pick,['手首を上向きに回転','手首を下向きに回転','掌を接触・荷重保持','解除して停止']):
 q=np.array(h['q']);sh=q[:2]+[0,.34];a,b=q[9:11];el=sh+.18*np.array([np.sin(a),-np.cos(a)]);wr=el+.18*np.array([np.sin(a+b),-np.cos(a+b)]);c,s=np.cos(q[13]),np.sin(q[13]);R=np.array([[c,-s],[s,c]]);p=wr+np.array([.025,0])@R.T
 verts=p+np.array([[-.035,-.02],[.035,-.02],[.035,.02],[-.035,.02]])@R.T
 ax.plot([q[0],sh[0]],[q[1],sh[1]],'o-',lw=6,color='#6f7881',alpha=.45);ax.plot([sh[0],el[0],wr[0]],[sh[1],el[1],wr[1]],'o-',color='#176b9c',lw=5)
 ax.add_patch(Polygon(verts,closed=True,facecolor='#fda849',edgecolor='#994e00'));ax.add_patch(Rectangle((.7,.665),.8,.035,facecolor='#aa9172'))
 if h['active']:
  for P,F in zip(np.array(h['corner_points'])[8:],np.array(h['corner_forces'])[8:]):
   ax.arrow(P[0],P[1],F[0]*.003,F[1]*.003,width=.0005,color='#b22323',length_includes_head=True,head_width=.003)
 ax.set_xlim(.60,.87);ax.set_ylim(.55,.94);ax.set_aspect('equal');ax.set_title(label+'\nθ = %.3f rad'%q[13],fontproperties=f);ax.set_xlabel('x (m)');ax.grid(alpha=.15)
axes[0].set_ylabel('y (m)');fig.suptitle(f'R19｜{n}分割の手首・掌の実行結果（縮約模型・実人体ではない）',fontproperties=f,fontsize=15);fig.tight_layout();fig.savefig(pathlib.Path(__file__).parent/'R19-body-pose-review.png',dpi=150)
