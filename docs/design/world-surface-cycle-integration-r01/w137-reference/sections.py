from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import numpy as np
P=Path(__file__).resolve().parent
plt.rcParams['font.family']='Noto Sans CJK JP'
colors={'AIR':'#ffffff','PELVIS':'#e3bd76','FEMUR':'#bf9251','FASCIA':'#202936','GMAX':'#b74049','GMED':'#e07976','GMIN':'#b56b9e','TFL':'#e49142','QUAD':'#702f9c','HAM':'#416b94','ADD':'#158270','ILIOPSOAS':'#85b5c0','OTHER':'#9b9b9b','FAT_SKIN':'#ebd77b'}
fig,axs=plt.subplots(2,5,figsize=(17,8.1),layout='constrained')
for r,l in enumerate('KL'):
 d=np.load(P.parent/'w137-body'/f'candidate-{l}.npz'); g=d['label_grid']; o=d['grid_origin_m']; s=float(d['step_m']); names=[str(x).removesuffix('_R').removesuffix('_L') for x in d['material_names']]
 cmap=ListedColormap([colors[n] for n in names])
 for c,z in enumerate([.650,.790,.880,1.025,1.150]):
  i=int(round((z-o[2])/s-.5)); ax=axs[r,c];ax.imshow(g[:,:,i].T,origin='lower',interpolation='nearest',extent=[o[0]*1000,(o[0]+g.shape[0]*s)*1000,o[1]*1000,(o[1]+g.shape[1]*s)*1000],vmin=-.5,vmax=len(names)-.5,cmap=cmap)
  ax.set_xlim(-235,235);ax.set_ylim(-175,175);ax.set_aspect('equal');ax.set_title(f'{l} 実断面 Z={(o[2]+(i+.5)*s)*1000:.1f} mm');ax.set_xlabel('左右 mm');ax.set_ylabel('前後 mm (負＝前)')
fig.legend([Patch(facecolor=v,label=k) for k,v in colors.items()],list(colors),loc='outside lower center',ncol=7,fontsize=10)
fig.suptitle('WORLD137 ｜実占有セルの材料ラベル・水平断面（人体MRIではない）',fontsize=17)
fig.savefig(P/'WORLD137-horizontal.png',dpi=140)
def cuts(v,f,axis,h):
 t=v[f];t=t[(t[:,:,axis].min(1)<h)&(t[:,:,axis].max(1)>h)];out=[];other=[i for i in range(3) if i!=axis]
 for a,b,c in t:
  pp=[]
  for x,y in [(a,b),(b,c),(c,a)]:
   if (x[axis]<h)!=(y[axis]<h):pp.append(x+(y-x)*(h-x[axis])/(y[axis]-x[axis]))
  if len(pp)==2:out.append(np.array(pp)[:,other]*1000)
 return out
fig,axs=plt.subplots(1,3,figsize=(14,6),layout='constrained')
for ax,axis,h,title in zip(axs,[1,0,0],[.00005,.10005,.15005],['前額断中央','矢状断 X=100.05mm','矢状断 X=150.05mm']):
 for folder,l,col in [('w136-body','H','#354967'),('w136-body','J','#8665B8'),('w137-body','K','#299B71'),('w137-body','L','#D67725')]:
  d=np.load(P.parent/folder/f'candidate-{l}.npz');ax.add_collection(LineCollection(cuts(d['outer_v'],d['outer_f'],axis,h),colors=col,linewidths=1.35,label=l))
 ax.set_xlim(-205,205);ax.set_ylim(510,1270);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(title);ax.set_xlabel('左右 mm' if axis==1 else '前後 mm');ax.set_ylabel('高さ mm')
axs[0].legend()
fig.suptitle('WORLD137｜旧H/Jと新K/Lの実外包縦断（同じ平面）',fontsize=17)
fig.savefig(P/'WORLD137-vertical.png',dpi=140)
