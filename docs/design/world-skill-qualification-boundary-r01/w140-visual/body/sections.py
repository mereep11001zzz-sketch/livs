from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np,json,hashlib
P=Path(__file__).resolve().parent
plt.rcParams['font.family']='Noto Sans CJK JP'
paths={l:P.parent.parent/'w139-body'/f'candidate-{l}.npz' for l in 'T'}
paths.update({p.stem.removeprefix('candidate-'):p for p in sorted((P.parent.parent/'w140-body').glob('candidate-*.npz'))})
colors={l:c for l,c in zip(paths,['#A92156','#22A4B5','#D67725','#191919','#335FC2','#3A975C','#9365B8','#AD9430','#B43D35'])}
def load(p):
 d=np.load(p); k='outer' if 'outer_v' in d else 'exterior';return d[k+'_v'],d[k+'_f']
def cuts(v,f,axis,h):
 t=v[f]; t=t[(t[:,:,axis].min(1)<h)&(t[:,:,axis].max(1)>h)]; other=[i for i in range(3) if i!=axis]
 if not len(t):return np.empty((0,2,2))
 u=t[:,[0,1,2]];w=t[:,[1,2,0]];mask=(u[:,:,axis]<h)!=(w[:,:,axis]<h)
 ok=np.sum(mask,axis=1)==2;u=u[ok][mask[ok]];w=w[ok][mask[ok]]
 pts=u+(w-u)*((h-u[:,axis])/(w[:,axis]-u[:,axis]))[:,None]
 return pts[:,other].reshape(-1,2,2)*1000
mesh={l:load(p) for l,p in paths.items()}
def connected_sections(seg):
 # Snap endpoints at 0.00001 mm; measure connectivity, not self-intersection.
 q=np.round(seg.reshape(-1,2)/1e-5).astype(np.int64);p,idx=np.unique(q,axis=0,return_inverse=True)
 adj=[set() for _ in p]
 for a,b in idx.reshape(-1,2):
  if a!=b:adj[a].add(b);adj[b].add(a)
 seen=set();comp=[]
 for i in range(len(adj)):
  if i in seen or not adj[i]:continue
  stack=[i];c=[];seen.add(i)
  while stack:
   j=stack.pop();c.append(j)
   for k in adj[j]:
    if k not in seen:seen.add(k);stack.append(k)
  v=p[c]*1e-5;comp.append({'point_count':len(c),'closed_degree2':all(len(adj[j])==2 for j in c),'x_min_mm':float(v[:,0].min()),'x_max_mm':float(v[:,0].max())})
 return comp
fig,axs=plt.subplots(2,3,figsize=(17,11),layout='constrained')
for ax,axis,h,title in zip(axs.flat,[1,0,0,1,1,0],[.00005,.10005,.15005,-.04005,.04005,.00005],['前額断 Y=.05mm','矢状断 X=100.05mm','矢状断 X=150.05mm','前額断 Y=-40.05mm','前額断 Y=40.05mm','正中矢状断 X=.05mm']):
 for l,(v,f) in mesh.items():
  seg=cuts(v,f,axis,h)
  if len(seg): ax.add_collection(LineCollection(seg,colors=colors[l],linewidths=1.4,label=l,alpha=.50 if l=='T' else .95))
 ax.set_xlim(-205,205);ax.set_ylim(700,1000);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(title);ax.set_xlabel('左右 mm' if axis==1 else '前後 mm（負＝前）');ax.set_ylabel('高さ mm')
axs[0,0].legend()
fig.suptitle('WORLD140｜局所接合部、旧T＋新候補の実外包断面（同じ平面）',fontsize=19)
fig.savefig(P/'WORLD140-vertical.png',dpi=130)
fig,axs=plt.subplots(2,4,figsize=(17,9),layout='constrained')
metrics={}
for ax,z in zip(axs.flat,[.76505,.78005,.79005,.79335,.80005,.81005,.84005,.88005]):
 metrics[str(z)]={}
 for l,(v,f) in mesh.items():
  seg=cuts(v,f,2,z)
  if len(seg):
   ax.add_collection(LineCollection(seg,colors=colors[l],linewidths=1.45,label=l,alpha=.50 if l=='T' else .95))
   pp=seg.reshape(-1,2);span=pp.max(axis=0)-pp.min(axis=0);perimeter=np.linalg.norm(seg[:,0]-seg[:,1],axis=1).sum()
   metrics[str(z)][l]={'span_left_right_mm':float(span[0]),'span_ap_mm':float(span[1]),'perimeter_sum_all_loops_mm':float(perimeter),'segment_count':len(seg),'connected_section_components':connected_sections(seg)}
 ax.set_xlim(-215,215);ax.set_ylim(-150,175);ax.set_aspect('equal');ax.grid(alpha=.2);ax.set_title(f'Z={z*1000:.2f}mm');ax.set_xlabel('左右 mm');ax.set_ylabel('前後 mm（負＝前）')
axs[0,0].legend()
fig.suptitle('WORLD140｜接合部の密な水平切断：位相変化と外形（体表実測ではない）',fontsize=19)
fig.savefig(P/'WORLD140-horizontal.png',dpi=130)
(P/'sections-metrics.json').write_text(json.dumps({'files':{l:{'path':str(p.relative_to(P.parent.parent)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for l,p in paths.items()},'limitations':'perimeter sum of triangle intersection lengths; not anatomical tape circumference; no landmark coincidence claimed','measurements':metrics},ensure_ascii=False,indent=2))
