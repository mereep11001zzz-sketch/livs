import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import pathlib
from importlib import import_module
R=import_module('render-review'); P=pathlib.Path(__file__).resolve().parent
plt.rcParams['font.family']='Noto Sans CJK JP'
def sections(v,f,axis,h):
 t=v[f]; t=t[(t[:,:,axis].min(1)<h)&(t[:,:,axis].max(1)>h)]
 out=[]
 for tri in t:
  points=[]
  for a,b in ((0,1),(1,2),(2,0)):
   x,y=tri[a],tri[b]
   if (x[axis]<h)!=(y[axis]<h):points.append(x+(y-x)*(h-x[axis])/(y[axis]-x[axis]))
  if len(points)==2:
   q=np.array(points)
   if np.max(np.abs(q[:,0]))<=.235:out.append(q[:,[1-axis,2]]*1000)
 return out
s=R.src/'stage1__field-local__geometry.npz'
files=[('M旧原本',s,None)]+[(f'X{i+1}',p,s) for i,p in enumerate(sorted((P.parent/'w134-mesh').glob('candidate-[DE].npz'),key=R.sha))]
if (P.parent/'w133-mesh/candidate-C.npz').exists(): files.append(('W133 C',P.parent/'w133-mesh/candidate-C.npz',s))
fig,axs=plt.subplots(1,3,figsize=(14,5),layout='constrained')
for ax,axis,h,label in zip(axs,[1,0,0],[.00005,.10005,.15005],['前額断（中央）','矢状断（X=+100.05mm）','矢状断（X=+150.05mm）']):
 for i,(name,path,base) in enumerate(files):
  v,f=R.load(path,base); lc=LineCollection(sections(v,f,axis,h),colors=['#1f3653','#e18637','#248e78','#8c5ca9'][i],linewidths=[2.2,1.6,1.1,1.1][i],alpha=.9,label=name);ax.add_collection(lc)
 ax.set_xlim(-205,205);ax.set_ylim(840,1140);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(label);ax.set_xlabel('左右 mm' if axis==1 else '前後 mm');ax.set_ylabel('高さ mm')
 for z in [950,1015,1080]:ax.axhline(z,color='#666',linestyle=':',lw=1)
axs[0].legend(fontsize=9,loc='upper left')
fig.suptitle('WORLD134｜実外周の縦断比較・固定高さは灰色破線',fontsize=17)
fig.savefig(P/'vertical-overlay.png',dpi=130)
