from model import *
from scipy.ndimage import label as wet_label
from scipy.interpolate import RegularGridInterpolator
from scipy.integrate import solve_ivp
# R15-inspired exact periodic synthetic hidden depression vs same observed plane. Not world terrain.
def terrain(x,y,hidden):return 10-.3*x-(3*np.sin(2*np.pi*x)**2*np.sin(2*np.pi*y)**2 if hidden else 0*y)
def field(n,mode):
 u=(np.arange(n)+.5)/n;x,y=np.meshgrid(u,u)
 if mode in ('truth','plane'):return terrain(x,y,mode=='truth')
 seg=int(mode[4:]);a=np.linspace(0,1,seg+1);X,Y=np.meshgrid(a,a);z=terrain(X,Y,True)
 return RegularGridInterpolator((a,a),z)(np.stack([y,x],axis=-1))
def setup(n,mode,conn,knots):
 z=field(n,mode);lab,roots=watershed(z,conn)
 if len(roots)==4:
  quadrant=(roots//n>=n//2)*2+(roots%n>=n//2);assert len(set(quadrant))==4
  order=np.argsort(quadrant);mapping=np.empty_like(order);mapping[order]=np.arange(4);lab=mapping[lab];roots=roots[order]
 c=capacity_curves(z,lab,n,knots)
 faces=shared_sections(lab,z)
 # one true outside face at x=1 with known sample trace identical for hidden/plane (9.7m).
 # candidate face min interpolation from cells (no invented ocean inflows).
 u=(np.arange(n)+.5)/n;outside={}
 for j in range(n):
  k=int(lab[j,-1]);outside.setdefault(k,[]).append((float(terrain(1.,u[j],True)),L/n))
 return z,lab,roots,c,faces,{k:np.array(v) for k,v in outside.items()}
# verify identical center and all edge locations, and count independent connected components at stages.
u=np.linspace(0,1,65);assert np.array_equal(terrain(u,0*u,True),terrain(u,0*u,False));assert np.array_equal(terrain(1+0*u,u,True),terrain(1+0*u,u,False))
obs=[]
for n in (48,96,192):
 for mode in ('truth','plane','grid4','grid8','grid16'):
  for conn in (4,8):
   z,lab,roots,cur,fs,ex=setup(n,mode,conn,1024)
   for h in (7.5,8.5,9.5,9.75,10.,10.1):
    mask=z<h;c,number=wet_label(mask,np.ones((3,3),int) if conn==8 else np.array([[0,1,0],[1,1,1],[0,1,0]]))
    # Graph over wet basins and physically open face. Independently label wet raster components,
    # record disagreement (e.g. split basin or D8 diagonal) rather than asserting unconditional equivalence.
    wetbasins=set(int(k) for k in np.unique(lab[mask]));parent={i:i for i in wetbasins}
    def find(i):
     while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
     return i
    for (i,j),f in fs.items():
     if i in parent and j in parent and float(f[:,0].min())<h:
      a,b=find(i),find(j);parent[max(a,b)]=min(a,b)
    graph=len(set(find(i) for i in parent))
    obs.append(dict(mode=mode,n=n,connectivity=f'D{conn}',stage_m=h,watershed_basins=len(roots),wet_raster_components=number,graph_wet_components=graph,component_count_mismatch=abs(number-graph),wet_area_m2=float(mask.sum()*A/(n*n)),actual_qualified=False))
write('HIDDEN-CONNECTIVITY.tsv',obs)
# Prior R15 non-identifiability preserved; exact observed anchors on 65 sampled points per edge and center.
dump('HIDDEN-ANCHORS.json',dict(shared_trace_samples=260,center_m=float(terrain(.5,.5,True)),same_observation=True,prior_R15=J(P/'NON-IDENTIFIABILITY.json'),actual_qualified=False))
def run(n,mode,conn,dt,stock,pulse,opened,adaptive=False):
 z,lab,roots,cur,fs,ext=setup(n,mode,conn,1024)
 N=len(roots);source=int(lab[n//4,n//4]);initial=np.zeros(N);initial[source]=stock
 allpairs=list(fs)
 def flow(hi,lo,f):return float(K*np.sum(f[:,1]*np.maximum(hi-np.maximum(lo,f[:,0]),0.)**1.5))
 def requests(v):
  h=inv(np.maximum(0,v),cur);uu=[];vv=[];q=[]
  for i,j in allpairs:
   donor,receiver=(i,j) if h[i]>=h[j] else (j,i)
   uu.append(donor);vv.append(receiver);q.append(flow(h[donor],h[receiver],fs[(i,j)]) if v[donor]>0 else 0.)
  d=np.zeros(N)
  if opened:
   for k,f in ext.items():d[k]=flow(h[k],-1e9,f) if v[k]>0 else 0.
  return np.array(uu,int),np.array(vv,int),np.array(q),d
 cp=np.arange(0,801,100.);maxerr=0.;limited=0
 if adaptive:
  def rhs(t,X,rate):
   u,v,q,d=requests(X[:N]);r=np.bincount(v,weights=q,minlength=N)-np.bincount(u,weights=q,minlength=N)-d;r[source]+=rate;return np.r_[r,d.sum()]
  V=np.r_[initial,0.];states=[]
  for t0,t1,rate in [(0,200,pulse/200),(200,800,0.)]:
   t=cp[(cp>=t0)&(cp<=t1)]
   sol=solve_ivp(lambda t,v:rhs(t,v,rate),(t0,t1),V,t_eval=t,atol=1e-7,rtol=1e-9,max_step=2)
   assert sol.success;states.extend(sol.y.T.tolist() if not states else sol.y.T.tolist()[1:]);V=sol.y[:,-1]
  mass_expect=stock+pulse*np.minimum(cp/200,1);maxerr=float(np.max(abs(np.asarray(states).sum(axis=1)-mass_expect))/max(1.,stock+pulse))
 else:
  V=initial.copy();out=0.;sup=stock;states=[[ *V,0.]]
  for i in range(round(800/dt)):
   t=i*dt;add=pulse/200*max(0.,min(t+dt,200)-min(t,200));V[source]+=add;sup+=add
   u,v,q,d=requests(V);q*=dt;d*=dt;req=np.bincount(u,weights=q,minlength=N)+d
   f=np.ones(N);pos=req>0;f[pos]=np.minimum(1,V[pos]/req[pos]);limited+=int((f<1-1e-12).sum());q*=f[u];d*=f
   V+=np.bincount(v,weights=q,minlength=N)-np.bincount(u,weights=q,minlength=N)-d;assert V.min()>-1e-8;V=np.maximum(0,V);out+=d.sum()
   maxerr=max(maxerr,abs(V.sum()+out-sup)/max(1.,sup))
   if (i+1)*dt%100<1e-8:states.append([*V,out])
 assert maxerr<1e-9
 return dict(mode=mode,n=n,connectivity=f'D{conn}',dt_s=dt,adaptive=adaptive,basins=N,source_basin=source,root_centers_xy=[[(int(k)%n+.5)/n,(int(k)//n+.5)/n] for k in roots],initial_m3=stock,finite_pulse_m3=pulse,open_boundary=opened,checkpoint_s=cp.tolist(),state_m3=states,max_mass_relative_error=maxerr,limited_steps=limited,actual_qualified=False)
if __name__=='__main__':
 r=[]
 for stock,pulse,opened in [(1000.,500.,True),(5000.,2000.,True),(5000.,2000.,False),(0.,0.,True)]:
  for mode,n,conn,dt,adapt in [('truth',192,4,.5,True),('truth',96,4,1,False),('truth',96,4,.5,False),('truth',192,4,.5,False),('truth',96,8,.5,False),('plane',96,4,.5,False),('grid4',96,4,.5,False),('grid16',96,4,.5,False)]:
   r.append(run(n,mode,conn,dt,stock,pulse,opened,adapt));dump('HIDDEN-DYNAMICS.json',r);print(stock,pulse,opened,mode,n,adapt,r[-1]['state_m3'][-1],flush=True)
