"""Actual mesh cuts and local groin branch metrics."""
import numpy as np,json,pathlib,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
P=pathlib.Path(__file__).resolve().parent
def sec(v,f,h,axis=2):
 t=v[f];z=t[:,:,axis];sel=(z.min(1)<h)&(z.max(1)>h);t=t[sel];z=z[sel];coords=[i for i in range(3) if i!=axis];ep=np.zeros((len(t),2,2));cnt=np.zeros(len(t),int)
 for a,b in [(0,1),(1,2),(2,0)]:
  ii=np.where((z[:,a]<h)!=(z[:,b]<h))[0];q=(h-z[ii,a])/(z[ii,b]-z[ii,a]);ep[ii,cnt[ii]]=t[ii,a][:,coords]+q[:,None]*(t[ii,b][:,coords]-t[ii,a][:,coords]);cnt[ii]+=1
 return ep
def comps(ep):
 u,idx=np.unique(np.round(ep.reshape(-1,2),8),axis=0,return_inverse=True);e=idx.reshape(-1,2);A=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(u),len(u))).tocsr();n,l=connected_components(A)
 return n,u,l
colors={'O':'#86888d','R2':'#c27441','S2':'#74509a','T':'#167a77'}
cases={}
for m in colors:
 d=np.load(P.parent/'w138-body/candidate-O.npz' if m=='O' else P/f'candidate-{m}.npz');cases[m]=(d['exterior_v'],d['exterior_f'])
out={}
for m,(v,f) in cases.items():
 central=sec(v,f,1e-5,0);r={'sagittal_center_lowest_z_mm':float(central[:,:,1].min()*1000),'sections':{}}
 for h in [.765,.780,.790,.795,.800,.805,.810,.820,.840,.880,.95,1.128]:
  ep=sec(v,f,h+.00005);n,u,l=comps(ep);prox=None
  if n==2:
   a=u[l==0];b=u[l==1]
   if a[:,0].mean()>b[:,0].mean():a,b=b,a
   prox=float((b[:,0].min()-a[:,0].max())*1000)
  r['sections'][str(h)]={'components':n,'gap_x_mm_if_two':prox,'width_mm':float(np.ptp(ep[:,:,0])*1000),'depth_mm':float(np.ptp(ep[:,:,1])*1000)}
 out[m]=r
(P/'section-results.json').write_text(json.dumps(out,indent=2)+'\n')
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(2,4,figsize=(16,8),layout='constrained')
planes=[(2,.78,'内腿下部候補'),(2,.795,'股下候補'),(2,.82,'分岐面'),(2,.88,'臀部候補'),(0,.00001,'正中縦断'),(0,.018,'内側近傍縦断'),(1,-.005,'前額中央'),(1,.070,'後方前額断')]
for a,(axis,h,label) in zip(axs.flat,planes):
 for m,(v,f) in cases.items():
  e=sec(v,f,h+1e-7,axis)
  a.add_collection(LineCollection(e*1000,colors=colors[m],linewidths=1.3))
 a.autoscale();a.set_aspect('equal');a.grid(alpha=.15);a.set_title(label+f' {h*1000:.1f}mm');c=[j for j in range(3) if j!=axis];a.set_xlabel('XYZ'[c[0]]+' mm');a.set_ylabel('XYZ'[c[1]]+' mm')
fig.legend(handles=[plt.Line2D([0],[0],color=c,label=m) for m,c in colors.items()],loc='outside lower center',ncol=4);fig.suptitle('WORLD139｜股下・前後・内腿局所の実断面比較（旧Oと独立R2/S2/T）',fontsize=16);fig.savefig(P/'WORLD139-sections.png',dpi=110)
