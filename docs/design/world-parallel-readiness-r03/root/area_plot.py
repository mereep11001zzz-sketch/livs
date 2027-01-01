from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent; R=P.parents[1]/'parallel-r02'; C=P.parent/'climate'
def get(p):
 with np.load(p) as a:return csr_matrix((a['weights'],a['indices'],a['indptr']),shape=tuple(a['shape']))
a=get(R/'root/remap-level4-q8.npz');b=get(C/'area-lev4-q16.npz')
v=np.asarray(abs(b-a).sum(1)).ravel().reshape(150,300)/2
lat=np.degrees(np.arcsin(np.linspace(1,-1,151)));lon=np.linspace(-180,180,301)
f,ax=plt.subplots(2,1,figsize=(10,7),gridspec_kw={'height_ratios':[3,1]})
p=ax[0].pcolormesh(lon,lat,v*100,cmap='magma',vmin=0,vmax=30,shading='flat')
ax[0].set(title='R02 vs R03: local overlap-weight difference (not a climate field)',xlabel='longitude (deg)',ylabel='latitude (deg)')
f.colorbar(p,ax=ax[0],label='total variation (%) [color cap 30%]')
ax[1].hist(v[v>1e-10]*100,bins=np.linspace(0,82,83),log=True,color='#346b9f')
ax[1].set(xlabel='target-cell weight difference (%)',ylabel='count',title=f'Max {v.max()*100:.2f}%, mean {v.mean()*100:.3f}% | new overlaps 5,048')
f.tight_layout();f.savefig(P/'area-local-difference.png',dpi=135)
