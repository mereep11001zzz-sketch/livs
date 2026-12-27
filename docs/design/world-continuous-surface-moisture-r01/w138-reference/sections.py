from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np,json,hashlib
P=Path(__file__).resolve().parent
plt.rcParams['font.family']='Noto Sans CJK JP'
paths={l:P.parent/folder/f'candidate-{l}.npz' for folder,ls in [('w136-body','HJ'),('w137-body','KL'),('w138-body','MNOPQ')] for l in ls}
paths={l:p for l,p in paths.items() if p.exists()}
colors={'H':'#354967','J':'#8665B8','K':'#299B71','L':'#D67725','M':'#A92156','N':'#156CB3','O':'#0C7778','P':'#191919','Q':'#A26013'}
def load(p):
 d=np.load(p); k='outer' if 'outer_v' in d else 'exterior';return d[k+'_v'],d[k+'_f']
def cuts(v,f,axis,h):
 t=v[f];t=t[(t[:,:,axis].min(1)<h)&(t[:,:,axis].max(1)>h)];out=[];other=[i for i in range(3) if i!=axis]
 for a,b,c in t:
  pp=[]
  for x,y in [(a,b),(b,c),(c,a)]:
   if (x[axis]<h)!=(y[axis]<h):pp.append(x+(y-x)*(h-x[axis])/(y[axis]-x[axis]))
  if len(pp)==2:out.append(np.array(pp)[:,other]*1000)
 return np.array(out)
mesh={l:load(p) for l,p in paths.items()}
fig,axs=plt.subplots(1,3,figsize=(14,6),layout='constrained')
for ax,axis,h,title in zip(axs,[1,0,0],[.00005,.10005,.15005],['前額断中央','矢状断 X=100.05mm','矢状断 X=150.05mm']):
 for l,(v,f) in mesh.items():
  ax.add_collection(LineCollection(cuts(v,f,axis,h),colors=colors[l],linewidths=1.30,label=l,alpha=.55 if l in 'HJKL' else .93))
 ax.set_xlim(-205,205);ax.set_ylim(510,1270);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(title);ax.set_xlabel('左右 mm' if axis==1 else '前後 mm');ax.set_ylabel('高さ mm')
axs[0].legend()
fig.suptitle('WORLD138｜旧H/J/K/Lと新候補の実外包縦断（同じ平面）',fontsize=17)
fig.savefig(P/'WORLD138-vertical.png',dpi=140)
fig,axs=plt.subplots(1,5,figsize=(17,4.5),layout='constrained')
metrics={}
for ax,z in zip(axs,[.65005,.79005,.88005,1.02505,1.15005]):
 metrics[str(z)]={}
 for l,(v,f) in mesh.items():
  seg=cuts(v,f,2,z);ax.add_collection(LineCollection(seg,colors=colors[l],linewidths=1.3,label=l,alpha=.5 if l in 'HJKL' else .95))
  if len(seg):
   pp=seg.reshape(-1,2); span=pp.max(axis=0)-pp.min(axis=0); perimeter=np.linalg.norm(seg[:,0]-seg[:,1],axis=1).sum()
   metrics[str(z)][l]={'span_left_right_mm':float(span[0]),'span_ap_mm':float(span[1]),'perimeter_sum_all_loops_mm':float(perimeter),'segment_count':len(seg)}
 ax.set_xlim(-235,235);ax.set_ylim(-175,175);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(f'Z={z*1000:.2f}mm');ax.set_xlabel('左右 mm');ax.set_ylabel('前後 mm（負＝前）')
axs[0].legend()
fig.suptitle('WORLD138｜実外包水平断面：幅・深さと曲線の違い（体表実測ではない）',fontsize=17)
fig.savefig(P/'WORLD138-horizontal.png',dpi=140)
(P/'sections-metrics.json').write_text(json.dumps({'files':{l:{'path':str(p.relative_to(P.parent)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for l,p in paths.items()},'limitations':'perimeter sum of all section triangle intersections, not anatomical tape circumference when separate legs or concavities; span is entire section not AIST landmark unless proved','measurements':metrics},ensure_ascii=False,indent=2))
