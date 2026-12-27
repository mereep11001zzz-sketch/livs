import pathlib,numpy as np,json,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
P=pathlib.Path(__file__).parent
exec((P.parent/'w141-body'/'sections-D.py').read_text().split('def sec')[1].split('plt.rcParams')[0].join(['def sec','']))
# sections uses actual exterior facets; material interfaces actual shared planar segments colored by ownership.
fig,ax=plt.subplots(2,5,figsize=(17,8),layout='constrained');planes=[(2,.76827,'Upper thigh'),(2,.790,'Below saddle'),(2,.88354,'Hip apex'),(1,.005,'Coronal'),(0,.100,'Sagittal')];res={}
for i,(n,path) in enumerate([('D',P.parent/'w141-body'/'candidate-D.npz'),('E',P/'coarse12-r1/candidate-E.npz')]):
 m=np.load(path);v=m['exterior_v'];f=m['exterior_f'];res[n]={}
 for j,(axis,h,title) in enumerate(planes):
  a=ax[i,j];h+=.000013
  if n=='D':
   lab=m['label_grid'];org=m['grid_origin_m'];step=float(m['step_m']);k=int(round((h-org[axis])/step-.5));inds=[a for a in range(3) if a!=axis];q=np.take(lab,k,axis=axis);extent=[org[inds[0]],org[inds[0]]+q.shape[0]*step,org[inds[1]],org[inds[1]]+q.shape[1]*step];a.imshow(q.T,origin='lower',extent=np.array(extent)*1000,cmap='tab20',interpolation='nearest',aspect='equal',alpha=.6)
  else:
   iv=m['tetra_v'];iff=m['interface_f'];io=m['interface_owner'];select=io[:,1]!=255;r=iv[iff[select]];hit=(r[:,:,axis].min(1)<h)&(r[:,:,axis].max(1)>h);ff=iff[select][hit];e=sec(iv,ff,h,axis);a.add_collection(LineCollection(e*1000,colors='#ba7c59',linewidths=.6,alpha=.85))
  e=sec(v,f,h,axis);a.add_collection(LineCollection(e*1000,colors='#192b35',linewidths=1.2));a.autoscale();a.set_aspect('equal');a.set_title(n+' '+title);a.set_xlabel('mm');a.set_ylabel('mm')
 for h in [.765,.780,.790,.795,.800,.805,.810,.820,.840,.880]:
  e=sec(v,f,h+.00007);nr,u,l=comps(e);res[n][str(h)]={'components':int(nr)}
fig.suptitle('WORLD142 R1 12mm | actual section contours and internal interfaces (D voxel vs E conforming tetra)');fig.savefig(P/'WORLD142-R1-sections.jpg',dpi=110);(P/'r1-section-results.json').write_text(json.dumps(res,indent=2)+'\n')
