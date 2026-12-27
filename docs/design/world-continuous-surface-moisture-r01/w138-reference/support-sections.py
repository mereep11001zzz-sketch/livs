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
d=np.load(P.parent/'w137-body/candidate-L.npz');g=d['label_grid'];o=d['grid_origin_m'];s=float(d['step_m']);names=[str(x).removesuffix('_R').removesuffix('_L') for x in d['material_names']]
colors={'AIR':'#fff','PELVIS':'#e3bd76','FEMUR':'#bf9251','FASCIA':'#202936','GMAX':'#b74049','GMED':'#e07976','GMIN':'#b56b9e','TFL':'#e49142','QUAD':'#702f9c','HAM':'#416b94','ADD':'#158270','ILIOPSOAS':'#85b5c0','OTHER':'#9b9b9b','FAT_SKIN':'#ebd77b'}
cmap=ListedColormap([colors[n] for n in names])
def cuts(v,f,h):
 t=v[f];t=t[(t[:,:,2].min(1)<h)&(t[:,:,2].max(1)>h)];out=[]
 for a,b,c in t:
  pp=[]
  for x,y in [(a,b),(b,c),(c,a)]:
   if (x[2]<h)!=(y[2]<h):pp.append(x+(y-x)*(h-x[2])/(y[2]-x[2]))
  if len(pp)==2:out.append(np.array(pp)[:,:2]*1000)
 return out
fig,axs=plt.subplots(2,5,figsize=(17,8.1),layout='constrained')
for r,l in enumerate('MQ'):
 m=np.load(P.parent/'w138-body'/f'candidate-{l}.npz');v,f=m['exterior_v'],m['exterior_f']
 for c,z in enumerate([.65005,.79005,.88005,1.02505,1.15005]):
  i=int(round((z-o[2])/s-.5));ax=axs[r,c];ax.imshow(g[:,:,i].T,origin='lower',interpolation='nearest',extent=[o[0]*1000,(o[0]+g.shape[0]*s)*1000,o[1]*1000,(o[1]+g.shape[1]*s)*1000],vmin=-.5,vmax=len(names)-.5,cmap=cmap,alpha=.68)
  ax.add_collection(LineCollection(cuts(v,f,z),color='#252525',linewidths=1.7,label=f'{l} 外皮'))
  ax.set_xlim(-235,235);ax.set_ylim(-175,175);ax.set_aspect('equal');ax.set_title(f'{l} 黒線 Z={z*1000:.2f} mm');ax.set_xlabel('左右 mm');ax.set_ylabel('前後 mm (負＝前)')
fig.legend([Patch(facecolor=v,label=k) for k,v in colors.items()],list(colors),loc='outside lower center',ncol=7,fontsize=10)
fig.suptitle('WORLD138 ｜新M/Q外皮と固定L占有ラベルの同座標比較（MRIではない）',fontsize=17)
fig.savefig(P/'WORLD138-support.png',dpi=140)
