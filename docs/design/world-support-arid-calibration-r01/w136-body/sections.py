"""Triangle sections in common body coordinates, no manufactured illustration."""
import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
P=pathlib.Path(__file__).resolve().parent
def sec(v,f,h,axis=2):
 t=v[f];z=t[:,:,axis]; sel=(z.min(1)<h)&(z.max(1)>h);t=t[sel];z=z[sel];coords=[i for i in range(3) if i!=axis]
 ep=np.zeros((len(t),2,2));cnt=np.zeros(len(t),int)
 for i,j in [(0,1),(1,2),(2,0)]:
  ii=np.where((z[:,i]<h)!=(z[:,j]<h))[0];a=(h-z[ii,i])/(z[ii,j]-z[ii,i]);ep[ii,cnt[ii]]=t[ii,i][:,coords]+a[:,None]*(t[ii,j][:,coords]-t[ii,i][:,coords]);cnt[ii]+=1
 return ep
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(3,4,figsize=(16,12),layout='constrained')
planes=[(2,.88354,'臀部後突候補'),(2,.9144,'股関節中心候補高'),(2,.76827,'最大腿囲候補高'),(1,-.0238,'股関節前後位置縦断')]
colors={'outer':'#222f3c','pelvic_bone':'#ac6b16','femoral_bone':'#b39320','other':'#258d88','muscle':'#973449'}
for row,m in enumerate('HIJ'):
 d=np.load(P/f'candidate-{m}.npz')
 meshes={n:(d[n+'_v'],d[n+'_f']) for n in colors}
 for col,(axis,h,lab) in enumerate(planes):
  ax=axs[row,col]
  for n,(v,f) in meshes.items():
   ep=sec(v,f,h+1e-6,axis)
   if len(ep):ax.add_collection(LineCollection(ep*1000,colors=colors[n],linewidths=1 if n!='outer' else 1.7))
  ax.autoscale();ax.set_aspect('equal');ax.grid(alpha=.18);ax.set_title(f'{m} | {lab} {h*1000:.1f}mm')
  c=[j for j in range(3) if j!=axis];ax.set_xlabel('XYZ'[c[0]]+' mm');ax.set_ylabel('XYZ'[c[1]]+' mm')
labels={'outer':'新外周','pelvic_bone':'骨盤骨代理','femoral_bone':'大腿骨代理','other':'その他組織代理','muscle':'筋群代理（重複除去）'}
fig.legend(handles=[plt.Line2D([0],[0],color=c,label=labels[n]) for n,c in colors.items()],loc='outside lower center',ncol=5)
fig.suptitle('WORLD136｜外周と内部支持の同一座標実三角形断面（診断候補・採用なし）',fontsize=17)
fig.savefig(P/'WORLD136-sections.png',dpi=110)
