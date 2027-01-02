from model import *
import dynamics as dyn
from scipy.interpolate import RegularGridInterpolator
def grid_sample(name,mode,n,vertices=False):
 seg=int(mode[4:]);x,y=coordinates(seg);q=terrain(name,orig[:,0,None,None]+x,orig[:,1,None,None]+y)
 u,v=np.meshgrid((np.arange(n)+.5)/n,(np.arange(n)+.5)/n);qq=np.column_stack([v.ravel(),u.ravel()])
 return np.stack([RegularGridInterpolator((np.linspace(0,1,seg+1),)*2,q[i])(qq).reshape(n,n) for i in range(N)])
def grid_profile(name,mode,steps):
 seg=int(mode[4:]);e,_=obs(name,seg);u=(np.arange(steps)+.5)/steps;res=[]
 for i,j,s,t in shared_edges():
  assert np.array_equal(e[i,s],e[j,t]);res.append(np.interp(u,np.linspace(0,1,seg+1),e[i,s]))
 return np.array(res)
def grid_bound(name,mode,n):
 seg=int(mode[4:]);e,_=obs(name,seg);u=(np.arange(n)+.5)/n;return np.interp(u,np.linspace(0,1,seg+1),e[dyn.outlet,3])
dyn.sample=grid_sample;dyn.profile=grid_profile;dyn.boundary=grid_bound
out=[]
for name in ['straight_valley','sinuous_river','reservoir_sill','hidden_river']:
 for n in (4,8,16):
  z=dyn.simulate(name,f'grid{n}',1,steps=128);out.append(z);dump('SYNTHETIC-OBSERVATION-DYNAMIC.json',out);print(name,n,z['outflow_m3'],flush=True)
