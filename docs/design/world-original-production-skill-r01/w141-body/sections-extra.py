"""Actual new skin cross sections and same-coordinate material slices."""
import pathlib,numpy as np,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from matplotlib.colors import ListedColormap
P=pathlib.Path(__file__).resolve().parent
# standalone section function (no build invocation)
def sec(v,f,h,axis=2):
 t=v[f];z=t[:,:,axis];sel=(z.min(1)<h)&(z.max(1)>h);t=t[sel];z=z[sel];coords=[i for i in range(3) if i!=axis];e=np.zeros((len(t),2,2));n=np.zeros(len(t),int)
 for a,b in [(0,1),(1,2),(2,0)]:
  i=np.where((z[:,a]<h)!=(z[:,b]<h))[0];u=(h-z[i,a])/(z[i,b]-z[i,a]);e[i,n[i]]=t[i,a][:,coords]+u[:,None]*(t[i,b][:,coords]-t[i,a][:,coords]);n[i]+=1
 return e
def comps(e):
 u,idx=np.unique(np.round(e.reshape(-1,2),7),axis=0,return_inverse=True);g=idx.reshape(-1,2);A=coo_matrix((np.ones(len(g)*2),(np.r_[g[:,0],g[:,1]],np.r_[g[:,1],g[:,0]])),shape=(len(u),len(u))).tocsr();n,l=connected_components(A);return n,u,l
plt.rcParams['font.family']='Noto Sans CJK JP'
fig,axs=plt.subplots(2,4,figsize=(16,8),layout='constrained')
planes=[(2,.76827,'腿最大候補'),(2,.790,'股下候補'),(2,.88354,'臀突候補'),(1,.005,'前額方向')]
colors={'AIR':'#f4f4f4','PELVIS':'#d9a447','FEMUR':'#e8c15c','GMAX':'#ac5357','GMED':'#bf6974','GMIN':'#8558a1','TFL':'#9352a3','QUAD':'#e0775b','HAM':'#8f3930','ADD':'#9c7058','OTHER':'#40887e','FAT_SKIN':'#e4cfaa'}
out={}
for i,m in enumerate(['A2','C']):
 d=np.load(P/f'candidate-{m}.npz');v=d['exterior_v'];f=d['exterior_f'];lab=d['label_grid'];org=d['grid_origin_m'];step=float(d['step_m']);names=list(d['material_names']);cmap=ListedColormap([colors[n[:-2] if n.endswith(('_R','_L')) else n] for n in names])
 for j,(a,h,name) in enumerate(planes):
  ax=axs[i,j];k=int(np.round((h-org[a])/step-.5));coords=[x for x in range(3) if x!=a];q=np.take(lab,k,axis=a);h=org[a]+(k+.5)*step+1e-6;ext=[org[coords[0]],org[coords[0]]+q.shape[0]*step,org[coords[1]],org[coords[1]]+q.shape[1]*step]
  ax.imshow(q.T,origin='lower',extent=np.array(ext)*1000,cmap=cmap,vmin=-.5,vmax=len(names)-.5,interpolation='nearest',aspect='equal');e=sec(v,f,h,a);ax.add_collection(LineCollection(e*1000,colors='#1d2630',linewidths=1.4))
  ax.set_title(f'{m} | {name} {h*1000:.1f}mm');ax.set_xlabel('XYZ'[coords[0]]+' mm');ax.set_ylabel('XYZ'[coords[1]]+' mm')
 out[m]={}
 for h in [.765,.780,.790,.795,.800,.805,.810,.820,.840,.880]:
  e=sec(v,f,h+.00007);n,u,l=comps(e);gap=None
  if n==2:
   a=u[l==0];b=u[l==1]
   if a[:,0].mean()>b[:,0].mean():a,b=b,a
   gap=float((b[:,0].min()-a[:,0].max())*1000)
  out[m][str(h)]={'components':n,'gap_x_mm_if_two':gap}
fig.suptitle('WORLD141｜新規連続外皮（黒）と同座標材質の実断面、採用ではない',fontsize=16)
fig.savefig(P/'WORLD141-extra-sections.png',dpi=110);(P/'section-extra-results.json').write_text(json.dumps(out,indent=2)+'\n')
