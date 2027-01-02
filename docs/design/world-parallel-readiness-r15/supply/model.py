from pathlib import Path
import numpy as np,csv,json,hashlib,os
from scipy.interpolate import PchipInterpolator
D=Path(os.environ.get('R15_OUTPUT',Path(__file__).resolve().parent));D.mkdir(exist_ok=True,parents=True)
R=Path(__file__).resolve().parents[2];P=R/'parallel-r14/supply'
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,r):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=r[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(r)
def lock():
 md={x['path']:x['sha256'] for x in J(P/'TRACK-MANIFEST.json')['files']}
 names=['TRACK-SUMMARY.json','R13-NEGATIVES.json','MATCHED-NUMERICAL-ROUTE.json','MATCHED-ROUTING-COMPARISON.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','TERRAIN-IDENTIFIABILITY.json','terrain.py']
 r=[]
 for n in names:
  p=P/n;assert H(p)==md[n];r.append(dict(path=str(p.relative_to(R)),sha256=H(p),bytes=p.stat().st_size))
 dump('source-lock.json',r)
# Synthetic known terrain formulas in normalized horizontal cell coordinates; elevations m.
def terrain(name,x,y):
 if name=='straight_valley':return 12-1.1*x+3*(y-1.27)**2
 if name=='sinuous_river':
  d=y-(1.4+.36*np.sin(np.pi*x/2));return 9-.65*x+2*d*d-2.7*np.exp(-(d/.12)**2)
 if name=='reservoir_sill':
  return 4+1.7*(x-2.24)**2+1.5*(y-1.45)**2+2.5*np.exp(-((x-3.65)/.19)**2)
 if name=='hidden_river':
  # invisible at all quarter-grid boundary samples and cell centers; same anchors as smooth plane.
  return 10-.3*x-3.0*(np.sin(2*np.pi*x)**2)*(np.sin(2*np.pi*y)**2)
 if name=='hidden_plane':return 10-.3*x+0*y
 if name=='plane':return 10-.8*x+.4*y
 raise ValueError(name)
names=['straight_valley','sinuous_river','reservoir_sill','hidden_river','hidden_plane','plane']
NX=4;NY=3;N=NX*NY;L=100.;A=L*L
orig=np.array([(x,y) for y in range(NY) for x in range(NX)],float)
def coordinates(n):
 v=np.linspace(0,1,n+1);x,y=np.meshgrid(v,v);return x,y
def obs(name,segments=4):
 u=np.linspace(0,1,segments+1);X=orig[:,0,None];Y=orig[:,1,None]
 return np.stack([terrain(name,X+u,Y+0*u),terrain(name,X+u,Y+1),terrain(name,X+0*u,Y+u),terrain(name,X+1,Y+u)],axis=1),terrain(name,X[:,0]+.5,Y[:,0]+.5)
def coons(edges,centers,u,v):
 # Shared linear traces, correction is exactly zero on boundary, one at center.
 e=np.stack([np.interp(u.ravel(),np.linspace(0,1,len(x[0])),x[0]).reshape(u.shape) for x in edges])
 n=np.stack([np.interp(u.ravel(),np.linspace(0,1,len(x[1])),x[1]).reshape(u.shape) for x in edges])
 w=np.stack([np.interp(v.ravel(),np.linspace(0,1,len(x[2])),x[2]).reshape(u.shape) for x in edges])
 q=np.stack([np.interp(v.ravel(),np.linspace(0,1,len(x[3])),x[3]).reshape(u.shape) for x in edges])
 c00=edges[:,0,0,None,None];c10=edges[:,0,-1,None,None];c01=edges[:,1,0,None,None];c11=edges[:,1,-1,None,None]
 def bil(x,y):return c00*(1-x)*(1-y)+c10*x*(1-y)+c01*(1-x)*y+c11*x*y
 base=(1-v)*e+v*n+(1-u)*w+u*q-bil(u,v)
 mid=(edges[:,:,len(edges[0,0])//2].sum(axis=1)/2)-(c00[:,0,0]+c10[:,0,0]+c01[:,0,0]+c11[:,0,0])/4
 return base+(centers-mid)[:,None,None]*16*u*(1-u)*v*(1-v)
def fan(edges,center,u,v):
 # Center-to-shared-edge ray interpolation; piecewise planar radial sectors, all observations retained.
 dx=u-.5;dy=v-.5;t=2*np.maximum(abs(dx),abs(dy));safe=np.where(t>0,t,1);ex=.5+dx/safe;ey=.5+dy/safe
 west=(abs(dx)>=abs(dy))&(dx<0);east=(abs(dx)>=abs(dy))&(dx>=0);south=~(west|east)&(dy<0)
 vals=[]
 for b in edges:
  grid=np.linspace(0,1,b.shape[1])
  z=np.where(west,np.interp(ey,grid,b[2]),np.where(east,np.interp(ey,grid,b[3]),np.where(south,np.interp(ex,grid,b[0]),np.interp(ex,grid,b[1]))));vals.append(z)
 return center[:,None,None]+t*(np.asarray(vals)-center[:,None,None])
def sample(name,mode,n,vertices=False):
 u,v=coordinates(n) if vertices else np.meshgrid((np.arange(n)+.5)/n,(np.arange(n)+.5)/n)
 if mode=='truth':return terrain(name,orig[:,0,None,None]+u,orig[:,1,None,None]+v)
 if mode=='corner_fan':
  e,c=obs(name,2);e=e[:,:,[0,-1]];return fan(e,c,u,v)
 e,c=obs(name,4)
 return fan(e,c,u,v) if mode=='edge_fan' else coons(e,c,u,v)
def levels(z):
 return np.sort(z.reshape(N,-1),axis=1)
def volume_at(z,h):
 return np.maximum(h[:,None]-z,0).mean(axis=1)*A
def curve(z,stages=512):
 z=np.sort(z.reshape(N,-1),axis=1);h=np.linspace(z.min(axis=1),z.max(axis=1)+6,stages).T
 # exact sums on point sample, use sorted prefix sums to evaluate all knots
 V=np.zeros_like(h)
 for i in range(N):
  k=np.searchsorted(z[i],h[i]);cum=np.r_[0,np.cumsum(z[i])];V[i]=(h[i]*k-cum[k])*A/len(z[i]);V[i,0]=0
 assert np.all(np.diff(V)>0)
 return h,V
def invert(vol,h,V):
 return np.array([np.interp(v,V[i],h[i]) if v<=V[i,-1] else h[i,-1]+(v-V[i,-1])/A for i,v in enumerate(vol)])
def shared_edges():
 # coordinate of each physical shared D4 face; east, north
 out=[]
 for i,(x,y) in enumerate(orig):
  if x<NX-1:out.append((i,i+1,3,2))
  if y<NY-1:out.append((i,i+NX,1,0))
 return out
def profile(name,mode,steps=64):
 e,c=obs(name,4 if mode!='corner_fan' else 2)
 if mode=='corner_fan':e=e[:,:,[0,-1]]
 a=[];u=(np.arange(steps)+.5)/steps
 for i,j,side,opp in shared_edges():
  assert np.array_equal(e[i,side],e[j,opp]);x,y=orig[i]
  if mode=='truth':q=terrain(name,x+1+0*u,y+u) if side==3 else terrain(name,x+u,y+1+0*u)
  else:q=np.interp(u,np.linspace(0,1,e.shape[-1]),e[i,side])
  a.append(q)
 return np.array(a)
def anchor_checks(name,mode):
 e,c=obs(name,4);z=sample(name,mode,16,True)
 err=[abs(z[:,8,8]-c).max()]
 for i,j in enumerate([z[:,0,::4],z[:,-1,::4],z[:,::4,0],z[:,::4,-1]]):err.append(abs(j-e[:,i]).max())
 shared=[]
 for i,j,s,t in shared_edges():
  f=[z[:,0,:],z[:,-1,:],z[:,:,0],z[:,:,-1]]
  shared.append(abs(f[s][i]-f[t][j]).max())
 return float(err[0]),float(max(err[1:])),float(max(shared))
