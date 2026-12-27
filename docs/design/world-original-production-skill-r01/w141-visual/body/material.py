import numpy as np
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
P=Path(__file__).parent;W=P.parent.parent
plt.rcParams['font.family']='Noto Sans CJK JP'
colors={'AIR':'#fff','PELVIS':'#e3bd76','FEMUR':'#bf9251','FASCIA':'#202936','GMAX':'#b74049','GMED':'#e07976','GMIN':'#b56b9e','TFL':'#e49142','QUAD':'#702f9c','HAM':'#416b94','ADD':'#158270','ILIOPSOAS':'#85b5c0','OTHER':'#9b9b9b','FAT_SKIN':'#ebd77b'}
files=[p for p in sorted((W/'w141-body').glob('candidate-*.npz')) if 'label_grid'in np.load(p).files]
fig,axs=plt.subplots(len(files),5,figsize=(17,4*len(files)+1),layout='constrained',squeeze=False)
for r,p in enumerate(files):
 d=np.load(p);g=d['label_grid'];o=d['grid_origin_m'];s=float(d['step_m']);names=[str(x).removesuffix('_R').removesuffix('_L') for x in d['material_names']]
 cmap=ListedColormap([colors[n] for n in names])
 for c,z in enumerate([.650,.790,.880,1.025,1.150]):
  i=int(round((z-o[2])/s-.5));ax=axs[r,c];ax.imshow(g[:,:,i].T,origin='lower',interpolation='nearest',extent=[o[0]*1000,(o[0]+g.shape[0]*s)*1000,o[1]*1000,(o[1]+g.shape[1]*s)*1000],vmin=-.5,vmax=len(names)-.5,cmap=cmap)
  ax.set_xlim(-245,245);ax.set_ylim(-175,185);ax.set_aspect('equal');ax.set_title(f'{p.stem} Z={(o[2]+(i+.5)*s)*1000:.1f} mm');ax.set_xlabel('左右 mm');ax.set_ylabel('前後 mm（負＝前）')
fig.legend([Patch(facecolor=v,label=k) for k,v in colors.items()],list(colors),loc='outside lower center',ncol=7,fontsize=10)
fig.suptitle('WORLD141｜同一座標の実占有セル材料区画（人工構造、人体MRIではない）',fontsize=17)
fig.savefig(P/'WORLD141-material.png',dpi=120)
