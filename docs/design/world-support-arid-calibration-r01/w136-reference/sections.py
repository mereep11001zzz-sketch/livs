from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np, importlib
R=importlib.import_module('render-review');P=Path(__file__).resolve().parent
plt.rcParams['font.family']='Noto Sans CJK JP'
def cuts(v,f,axis,h):
 t=v[f];t=t[(t[:,:,axis].min(1)<h)&(t[:,:,axis].max(1)>h)];out=[];other=[i for i in range(3) if i!=axis]
 for a,b,c in t:
  pp=[]
  for x,y in [(a,b),(b,c),(c,a)]:
   if (x[axis]<h)!=(y[axis]<h): pp.append(x+(y-x)*(h-x[axis])/(y[axis]-x[axis]))
  if len(pp)==2:
   q=np.array(pp)
   if np.max(abs(q[:,0]))<.235:out.append(q[:,other]*1000)
 return out
cands=[P.parent/'w136-body'/('candidate-'+i+'.npz') for i in 'HIJ']
dats=[np.load(p) for p in cands]
groups=[('outer','外包','#202A3F',2.2),('bone_union','骨代理','#E29D2C',1.9),('other','その他','#6D9C9D',1.5),('muscle','筋占有','#A62F42',1.5),('fat_residual','脂肪残余','#A9A24D',.8)]
fig,axs=plt.subplots(3,5,figsize=(16,10),layout='constrained')
for r,d in enumerate(dats):
 for c,z in enumerate([.6505,.7905,.8805,1.0255,1.1505]):
  ax=axs[r,c]
  for k,l,col,w in groups:
   ax.add_collection(LineCollection(cuts(d[k+'_v'],d[k+'_f'],2,z),colors=col,linewidths=w,label=l,alpha=.88))
  ax.set_xlim(-220,220);ax.set_ylim(-180,180);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(f'{chr(72+r)} 高さ {z*1000:.1f} mm');ax.set_xlabel('左右 mm');ax.set_ylabel('前後 mm')
axs[0,0].legend(fontsize=8,loc='lower left')
fig.suptitle('WORLD136｜実候補メッシュの内部と外包（構造代理であり人体MRI断面ではない）',fontsize=17)
fig.savefig(P/'WORLD136-internal-horizontal.png',dpi=140)
files=[('旧F',np.load(P.parent/'w135-body/candidate-F.npz'),'exterior'),('旧G',np.load(P.parent/'w135-body/candidate-G.npz'),'exterior'),('H',dats[0],'outer'),('I',dats[1],'outer')]
fig,axs=plt.subplots(1,3,figsize=(14,6),layout='constrained')
for ax,axis,h,title in zip(axs,[1,0,0],[.00005,.10005,.15005],['前額断中央','矢状断 X=100.05mm','矢状断 X=150.05mm']):
 for (l,d,k),col,lw in zip(files,['#354967','#8665B8','#299B71','#D67725'],[2.1,1.5,1.1,1.1]):
  ax.add_collection(LineCollection(cuts(d[k+'_v'],d[k+'_f'],axis,h),colors=col,linewidths=lw,label=l))
 ax.set_xlim(-205,205);ax.set_ylim(520,1260);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(title);ax.set_xlabel('左右 mm' if axis==1 else '前後 mm');ax.set_ylabel('高さ mm')
axs[0].legend()
fig.suptitle('WORLD136｜旧F/Gと新H/Iの実外包縦断',fontsize=17)
fig.savefig(P/'WORLD136-vertical.png',dpi=140)
