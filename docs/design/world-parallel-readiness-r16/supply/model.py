from pathlib import Path
import numpy as np,csv,json,hashlib,os
from scipy.integrate import quad
from scipy.optimize import brentq
D=Path(os.environ.get('R16_OUTPUT',Path(__file__).resolve().parent));D.mkdir(exist_ok=True,parents=True)
R=Path(__file__).resolve().parents[2];P=R/'parallel-r15/supply'
L=100.;A=L*L;K=np.sqrt(2*9.81)*(2/3)**1.5
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,r):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=r[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(r)
def lock():
 names=['TRACK-SUMMARY.json','NON-IDENTIFIABILITY.json','DYNAMIC-COMPARISON.tsv','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','model.py','dynamics.py','OBSERVATION-BUDGET.tsv','TRACK-MANIFEST.json']
 md={x['path']:x['sha256'] for x in J(P/'TRACK-MANIFEST.json')['files']}
 r=[]
 for n in names:
  p=P/n;h=H(p)
  if n!='TRACK-MANIFEST.json':assert h==md[n]
  r.append(dict(path=str(p.relative_to(R)),sha256=h,bytes=p.stat().st_size))
 dump('source-lock.json',r)
# Rectangular analytic basins in one 100 m × 100 m cell: split at x=.5; exact shared saddle profiles.
# b0, b1 are bottom levels; saddle S common; beta transverse bowl curvature.
CASES={'symmetric':(0.,0.,1.,4.),'asymmetric':(.2,-.5,1.2,3.),'shallow_saddle':(.1,.15,.3,1.2)}
def z_known(name,x,y):
 b0,b1,s,beta=CASES[name]
 b=np.where(x<=.5,b0,b1);xc=np.where(x<=.5,.25,.75)
 return b+(s-b)*((x-xc)/.25)**2+beta*(y-.5)**2
def v_exact(name,side,h):
 # exact in y (bounded parabola), independent adaptive quadrature in x; volume in m³.
 b0,b1,s,beta=CASES[name];b=[b0,b1][side]
 if h<=b:return 0.
 alpha=(s-b)/.25**2
 xmax=min(.25,np.sqrt((h-b)/alpha))
 def f(x):
  d=max(0.,h-b-alpha*x*x);ym=min(.5,np.sqrt(d/beta));return 2*(d*ym-beta*ym**3/3)
 # y clipping threshold break
 bp=np.sqrt(max(0.,h-b-beta*.25)/alpha)
 v=2*A*quad(f,0,xmax,epsabs=1e-10,epsrel=1e-10,points=[bp] if 0<bp<xmax else None)[0]
 return float(v)
def h_exact(name,side,V):
 b0,b1,S,beta=CASES[name];b=[b0,b1][side]
 if V<=0:return b
 alpha=(S-b)/.25**2;d=np.sqrt(V*2*np.sqrt(alpha*beta)/(A*np.pi))
 if d<=min(S-b,beta*.25):return b+d
 u=max(b+1.,S+V/(A/2)+beta)
 return float(brentq(lambda h:v_exact(name,side,h)-V,b,u,xtol=1e-10))
def q_exact(name,hi,lo):
 # broad-crested saddle cross section integrated independently in y, continuous elevation known.
 b0,b1,s,beta=CASES[name]
 if hi<=max(lo,s):return 0.
 ymax=min(.5,np.sqrt((hi-s)/beta))
 bp=np.sqrt(max(0.,lo-s)/beta)
 return 2*K*L*quad(lambda y:max(hi-max(lo,s+beta*y*y),0.)**1.5,0,ymax,epsabs=1e-10,epsrel=1e-10,points=[bp] if 0<bp<ymax else None)[0]
def capacity_curves(z,labels,n,knots=1024):
 vals=[]
 for j in range(int(labels.max())+1):
  a=np.sort(z[labels==j]);area=A/(n*n);h=np.linspace(a[0],a[-1]+10,knots);k=np.searchsorted(a,h);S=np.r_[0.,np.cumsum(a)];V=(h*k-S[k])*area;V[0]=0
  assert np.all(np.diff(V)>0)
  vals.append((h,V,len(a)*area))
 return vals
def inv(V,curves):
 return np.array([np.interp(v,vv,hh) if v<=vv[-1] else hh[-1]+(v-vv[-1])/area for v,(hh,vv,area) in zip(V,curves)])
def vol(h,curve):
 hh,V,area=curve
 return float(np.interp(h,hh,V) if h<=hh[-1] else V[-1]+(h-hh[-1])*area)
# Flow grid watershed: steepest descent on cell centers, plateau connects by deterministic lower-index tie.
# Strict D4 vs D8; plateau union is retained as ambiguity if not physically justified.
def watershed(z,conn=4):
 n,m=z.shape;idx=np.arange(n*m).reshape(n,m);target=idx.copy();best=z.copy()
 shifts=[(-1,0),(1,0),(0,-1),(0,1)]
 if conn==8:shifts += [(-1,-1),(-1,1),(1,-1),(1,1)]
 # select greater drop per unit distance, tie index; plateau no fabricated flow.
 slope=np.zeros_like(z)
 for dy,dx in shifts:
  yy,xx=np.indices(z.shape);y=yy+dy;x=xx+dx;ok=(y>=0)&(y<n)&(x>=0)&(x<m);yc=np.clip(y,0,n-1);xc=np.clip(x,0,m-1);drop=(z-z[yc,xc])/np.hypot(dy,dx);cand=idx[yc,xc]
  choose=ok&(drop>0)&((drop>slope)|((drop==slope)&(cand<target)))
  target=np.where(choose,cand,target);slope=np.where(choose,drop,slope)
 # collapse equal-elevation local minima connected by D4/D8; no invented direction.
 dest=target.ravel();roots=np.arange(n*m);roots=dest.copy()
 for _ in range(int(np.ceil(np.log2(n*m)))+2):
  nxt=roots[roots]
  if np.array_equal(nxt,roots):break
  roots=nxt
 assert np.all(dest[roots]==roots)
 raw=np.unique(roots);parent={int(i):int(i) for i in raw}
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for i in raw:
  y,x=divmod(int(i),m)
  for dy,dx in shifts:
   yy=y+dy;xx=x+dx
   if 0<=yy<n and 0<=xx<m:
    j=yy*m+xx
    if j in parent and z.flat[j]==z.flat[i]:
     a,b=find(int(i)),find(j);parent[max(a,b)]=min(a,b)
 merged={int(i):find(int(i)) for i in raw};allroot=np.array([merged[int(i)] for i in roots]);r,labels=np.unique(allroot,return_inverse=True)
 return labels.reshape(z.shape),r
def mesh(name,n):
 u=(np.arange(n)+.5)/n;x,y=np.meshgrid(u,u);return z_known(name,x,y)
def shared_sections(labels,z,known=None):
 # D4 physical faces only; each raster face has L/n width; diagonal route is not a physical face.
 n=labels.shape[0];faces={}
 for axis in (0,1):
  if axis==0:a,b=labels[:-1,:],labels[1:,:];za,zb=z[:-1,:],z[1:,:]
  else:a,b=labels[:,:-1],labels[:,1:];za,zb=z[:,:-1],z[:,1:]
  for y,x in np.argwhere(a!=b):
   i,j=sorted((int(a[y,x]),int(b[y,x])));xx=(x+(.5 if axis==0 else 1))/n;yy=(y+(1 if axis==0 else .5))/n
   h=float(z_known(known,xx,yy)) if known else float(max(za[y,x],zb[y,x]))
   faces.setdefault((i,j),[]).append((h,L/n))
 return {ij:np.array(f) for ij,f in faces.items()}
