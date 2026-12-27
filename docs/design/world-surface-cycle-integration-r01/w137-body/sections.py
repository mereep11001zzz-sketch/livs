"""Exact cell-center material cross sections of shared mesh partition (not illustrative anatomy)."""
import pathlib,json,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
P=pathlib.Path(__file__).resolve().parent
fig,axs=plt.subplots(2,4,figsize=(16,8),layout='constrained')
planes=[(2,.885,'臀部候補横断'),(2,.915,'股関節候補横断'),(2,.770,'大腿候補横断'),(1,-.025,'股関節候補縦断')]
colors={'AIR':'#f2f2f2','PELVIS':'#d1a04b','FEMUR':'#f3ce71','FASCIA':'#353d43','GMAX':'#9d454d','GMED':'#dc776e','GMIN':'#b32168','TFL':'#7b5191','QUAD':'#cc5437','HAM':'#943328','ADD':'#af7054','ILIOPSOAS':'#8c1756','OTHER':'#538984','FAT_SKIN':'#e8c99b'}
plt.rcParams['font.family']='Noto Sans CJK JP'
for i,mode in enumerate('KL'):
 d=np.load(P/f'candidate-{mode}.npz');lab=d['label_grid'];origin=d['grid_origin_m'];step=float(d['step_m']);names=list(d['material_names'])
 cmap=ListedColormap([colors[n[:-2] if n.endswith(('_R','_L')) else n] for n in names])
 for j,(a,h,name) in enumerate(planes):
  ax=axs[i,j];k=int(np.round((h-origin[a])/step-.5));coords=[x for x in range(3) if x!=a];v=np.take(lab,k,axis=a)
  ext=[origin[coords[0]],origin[coords[0]]+v.shape[0]*step,origin[coords[1]],origin[coords[1]]+v.shape[1]*step]
  ax.imshow(v.T,origin='lower',extent=np.array(ext)*1000,cmap=cmap,vmin=-.5,vmax=len(names)-.5,interpolation='nearest',aspect='equal')
  ax.set_title(f'{mode} | {name} {1000*(origin[a]+(k+.5)*step):.0f}mm');ax.set_xlabel('XYZ'[coords[0]]+' mm');ax.set_ylabel('XYZ'[coords[1]]+' mm')
  ax.set_xlim(np.array(ext[:2])*1000);ax.set_ylim(np.array(ext[2:])*1000)
fig.legend(handles=[Patch(color=v,label=k) for k,v in colors.items() if k!='AIR'],loc='outside lower center',ncol=6)
fig.suptitle('WORLD137｜単一材料占有格子の実断面、各色は排他的所有（外観・支持は不合格）',fontsize=16)
fig.savefig(P/'WORLD137-material-sections.png',dpi=110)
