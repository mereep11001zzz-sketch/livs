import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import hashlib,json, pathlib
from importlib import import_module
R=import_module('render-review');P=pathlib.Path(__file__).resolve().parent
plt.rcParams['font.family']='Noto Sans CJK JP'
def sections(v,f,z):
 tri=v[f]; tri=tri[(tri[:,:,2].min(1)<z)&(tri[:,:,2].max(1)>z)]
 out=[]
 for t in tri:
  points=[]
  for a,b in [(0,1),(1,2),(2,0)]:
   x,y=t[a],t[b]
   if (x[2]<z)!=(y[2]<z):points.append(x+(y-x)*(z-x[2])/(y[2]-x[2]))
  if len(points)==2:
   p=np.array(points)[:,:2]
   if np.max(abs(p[:,0]))<.235:out.append(p*1000)
 return out
s=R.src/'stage1__field-local__geometry.npz'
files=[('M旧原本',s,None)]+[(f'X{i+1}',p,s) for i,p in enumerate(sorted((P.parent/'w134-mesh').glob('candidate-[DE].npz'),key=R.sha))]
if (P.parent/'w133-mesh/candidate-C.npz').exists(): files.append(('W133 C',P.parent/'w133-mesh/candidate-C.npz',s))
fig,axs=plt.subplots(2,3,figsize=(12,8),layout='constrained')
for ax,z in zip(axs.flat,[.9505,.9805,1.0145,1.0155,1.0455,1.0795]):
 for i,(name,path,base) in enumerate(files):
  v,f=R.load(path,base); col=['#1f3653','#e18637','#248e78','#8c5ca9'][i]; lc=LineCollection(sections(v,f,z),colors=col,linewidths=[2.2,1.8,1.1,1.1][i],alpha=.86,label=name);ax.add_collection(lc)
 ax.set_xlim(-205,205); ax.set_ylim(-165,165);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(f'高さ {z*1000:.1f} mm');ax.set_xlabel('左右 mm');ax.set_ylabel('前後 mm')
axs.flat[0].legend(loc='lower left',fontsize=9)
fig.suptitle('WORLD134｜実メッシュ水平断面の重ね合わせ（人工基礎、皮膚外周相当のみ）',fontsize=16)
fig.savefig(P/'section-overlay.png',dpi=130)
