"""Exact triangle intersections and reference-plane comparison; display inner proxy outside new envelope."""
import pathlib,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from PIL import Image
P=pathlib.Path(__file__).resolve().parent
s=np.load(P.parent/'w132-body/parallel/field-local.npz')
# Load only function definitions; no generation or output side-effects after function definitions.
exec((P/'build.py').read_text().split('# produce raw reference candidate')[0])
oldv=[];oldf=[];offset=0
for p in ['waist','pelvis','thigh.R','thigh.L']:
 v=s[f'{p}_3_v'];f=s[f'{p}_3_f'];oldv.append(v);oldf.append(f+offset);offset+=len(v)
oldv=np.concatenate(oldv);oldf=np.concatenate(oldf)
cases={m:(np.load(P/f'candidate-{m}.npz')['exterior_v'],np.load(P/f'candidate-{m}.npz')['exterior_f']) for m in 'FG'}
cases['M']=(oldv,oldf)
colors={'M':'#697078','F':'#237f90','G':'#b04536'}
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,ax=plt.subplots(2,4,figsize=(16,8),layout='constrained')
planes=[(2,.7682743362831859,'推定最大腿面'),(2,ztroch,'大転子高'),(2,zhip,'臀部後突点高'),(2,zw,'腰最小幅高'),(0,0.0,'中央縦断'),(0,.10,'右腿軸縦断'),(0,.15,'右外側縦断'),(1,0.0,'正中深さ縦断')]
parts=['waist','pelvis','thigh.R','thigh.L']
for i,(axis,h,label) in enumerate(planes):
 a=ax.flat[i];coords=[i for i in range(3) if i!=axis]
 for p in parts:
  q=s[f'{p}_2_v'];f=s[f'{p}_2_f'];ep=sec(q,f,h+1e-6,axis)
  if len(ep):a.add_collection(LineCollection(ep*1000,colors='#7d4ca4',linewidths=.65,alpha=.55))
 for m,(v,f) in cases.items():
  q=sec(v,f,h+1e-6,axis)
  if len(q):a.add_collection(LineCollection(q*1000,colors=colors[m],linewidths=1.3,label=m,alpha=.9))
 a.autoscale();a.set_aspect('equal');a.grid(alpha=.15);a.set_title(f'{label} {h*1000:.1f}mm');a.set_xlabel('XYZ'[coords[0]]+' mm');a.set_ylabel('XYZ'[coords[1]]+' mm')
handles=[plt.Line2D([0],[0],color=colors[m],label=m) for m in 'MFG']+[plt.Line2D([0],[0],color='#7d4ca4',label='旧筋層外周')]
fig.legend(handles=handles,loc='outside lower center',ncol=4);fig.suptitle('WORLD135｜新規外周と固定旧筋層の実メッシュ断面（紫が外へ出る候補は未成立）',fontsize=16)
fig.savefig(P/'WORLD135-sections.png',dpi=110)
# local positive field points by part and coordinate range, use exact data not silently bend tissues
import json
r=json.load(open(P/'results.json'));loc={}
for m,x in r['candidate'].items():
 rows={}
 for p in parts:
  v=s[f'{p}_2_v'];phi=field(v[:,0],v[:,1],v[:,2],x['adjust_m']);u=v[phi>.0001]
  rows[p]={'outside_count':len(u),'bbox_mm':(np.array([u.min(0),u.max(0)])*1000).tolist() if len(u) else None}
 loc[m]=rows
(P/'outside-locations.json').write_text(json.dumps(loc,indent=2)+'\n')
