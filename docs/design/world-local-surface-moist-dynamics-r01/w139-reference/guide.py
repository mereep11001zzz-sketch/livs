from pathlib import Path
import numpy as np,json
from scipy.interpolate import PchipInterpolator
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
plt.rcParams['font.family']='Noto Sans CJK JP'
# Deliberately manual speculative diagnostic landmark paths (no scan derived data).
def path(points): return np.array(points,float)
base={
'outer':path([[149,0,1260],[136,0,1128],[142,4,1050],[170,2,930],[174,6,884],[181,1,800],[173,0,765],[160,0,680],[145,0,520]]),
'medial-front':path([[0,-10,793],[10,-32,788],[22,-46,771],[32,-52,735],[39,-51,680],[40,-35,520]]),
'medial-back':path([[0,15,793],[11,35,790],[23,48,774],[34,53,736],[40,52,680],[40,35,520]]),
'anterior':path([[13,-91,826],[42,-103,839],[73,-110,854],[109,-86,876],[138,-57,893]]),
'posterior':path([[12,99,814],[36,122,817],[60,130,822],[91,125,831],[116,107,840]]),
'midline':path([[0,-106,1260],[0,-104,1128],[0,-111,884],[0,-90,840],[0,-42,809],[0,-10,793],[0,15,793],[0,58,810],[0,96,845],[0,120,884],[0,116,1020],[0,122,1128],[0,116,1260]]),
'cleft':path([[0,120,990],[0,126,940],[0,133,900],[0,125,860],[0,99,814]])}
def interp(p):
 t=np.arange(len(p));return np.column_stack([PchipInterpolator(t,p[:,i])(np.linspace(0,len(p)-1,120)) for i in range(3)])
curves={}
for n,p in base.items():
 if n in ['midline','cleft']:curves[n]=p
 else:
  curves[n+'-R']=p;curves[n+'-L']=p*np.array([-1,1,1])
cols={'outer':'#425970','medial':'#C24C59','anterior':'#1C978B','posterior':'#C48A2C','midline':'#6F5BA5','cleft':'#8D622D'}
def color(n):return cols[next(k for k in cols if n.startswith(k))]
views=[('正面（前）',(0,-1,0)),('背面（後）',(0,1,0)),('右側',(1,0,0)),('前斜め',(1,-1,.18)),('後斜め',(1,1,.18))]
def project(v,c):
 n=np.array(c,float);n/=np.linalg.norm(n);right=np.cross([0,0,1],n);right/=np.linalg.norm(right);up=np.cross(n,right);q=v-np.array([0,0,880]);return np.column_stack([q@right,q@up])
fig,axs=plt.subplots(2,3,figsize=(16,11),layout='constrained')
for ax,(title,c) in zip(axs.flat,views):
 for key,p in curves.items():
  # All construction curves projected (no occlusion simulation). Dash opposite-side features.
  v=project(interp(p),c); d=project(p,c); hidden=(key.startswith('posterior') or key=='cleft') and c[1]<0 or key.startswith('anterior') and c[1]>0
  ax.plot(*v.T,color=color(key),lw=2.2,ls='--' if hidden else '-');ax.scatter(*d.T,color=color(key),s=9,alpha=.65)
 ax.set_xlim(-235,235);ax.set_ylim(-400,430);ax.set_aspect('equal');ax.grid(alpha=.17);ax.set_title(title);ax.set_xlabel('投影水平軸 mm');ax.set_ylabel('局所上下 mm（Z880原点）')
for col,name in [(v,k) for k,v in cols.items()]: axs.flat[5].plot([],[],c=col,lw=2.8,label=name)
axs.flat[5].legend(loc='center',fontsize=14,frameon=False);axs.flat[5].axis('off')
fig.suptitle('WORLD139 ｜局所3D拘束線の投影（独自仮説、実測体表・完成モデルではない）',fontsize=21)
fig.savefig(P/'WORLD139-guide.png',dpi=130)
(P/'landmark-lines.json').write_text(json.dumps({'units':'mm','axes':'X right+, Y posterior+, Z floor+','status':'manual hypothesis curves, not human measurements; no scan, no prior mesh geometry used','interpolation':'PCHIP separately in xyz by common control parameter','curves':{k:p.tolist() for k,p in curves.items()}},ensure_ascii=False,indent=2))
