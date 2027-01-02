from topology import *
from scipy.integrate import solve_ivp
K=np.sqrt(2*9.81)*(2/3)**1.5
def curves(z,lab,cell_area=1.):
 out=[]
 for i in range(int(lab.max())+1):
  zz=z[lab==i];h=np.unique(zz);V=np.array([cell_area*np.maximum(t-zz,0).sum() for t in h]);assert np.all(np.diff(V)>0)
  out.append((h,V,float(len(zz)*cell_area)))
 return out
def stage(v,curve):
 h,V,A=curve
 if v<=0:return float(h[0])
 return float(np.interp(v,V,h) if v<V[-1] else h[-1]+(v-V[-1])/A)
def volume(h,curve):
 H,V,A=curve
 return float(np.interp(h,H,V) if h<=H[-1] else V[-1]+(h-H[-1])*A)
def flow(ha,hb,f):
 # Positive-width faces only. Wet head 3/2 law continuous at each crest and equal stages.
 if ha<=hb:return 0.
 return float(K*np.sum(f[:,1]*np.maximum(ha-np.maximum(hb,f[:,0]),0.)**1.5))
def implicit(v1,v2,c1,c2,f,dt):
 if v1<=0 or dt<=0 or not len(f):return 0.
 h1=stage(v1,c1);h2=stage(v2,c2) if c2 is not None else -1e9
 if flow(h1,h2,f)==0:return 0.
 # monotone residual; implicit transfer never overshoots equilibrium or creates water.
 l=0.;u=v1
 for _ in range(45):
  q=(l+u)/2;ha=stage(v1-q,c1);hb=stage(v2+q,c2) if c2 is not None else -1e9
  res=q-dt*flow(ha,hb,f)
  if res>0:u=q
  else:l=q
 return (l+u)/2
def setup(name,tie):
 z=fixtures()[name];lab,root,amb,ev=plateau_route(z,4,tie);cur=curves(z,lab);fs={ij:np.asarray(v,float) for ij,v in faces(z,lab).items()}
 # east outer boundary physical width 1 per grid cell, actual synthetic crest equals boundary elevation.
 ext={}
 for y in range(z.shape[0]):
  i=int(lab[y,-1]);ext.setdefault(i,[]).append([float(z[y,-1]),1.])
 return z,lab,cur,fs,{i:np.array(v) for i,v in ext.items()}
T=60.;pulse=15.;cp=np.arange(0,T+1,5.)
def specs(name):
 z,lab,cur,fs,ext=setup(name,'min');m=len(cur);src=int(lab[1,1]) if name!='single_outlet' else 0
 def init(h):
  v=np.zeros(m);v[src]=volume(h,cur[src]);return v
 if name=='single_outlet':return [('finite_drain',init(1.3),1.,True),('no_water',np.zeros(m),0.,True)]
 if name=='three_basin_saddles':return [('two_thresholds',init(2.6),2.,False),('open_high',init(5.3),3.,True),('open_proven_overflow',init(12.),3.,True)]
 if name=='drain_split':return [('merge_then_split',np.array([volume(2.,c) for c in cur]),0.,True),('spill_rewet',init(1.35),.5,True)]
 return [('below_sill',init(.5),0.,False),('spill_wet_dry',init(1.35),1.,False),('open_high',init(4.3),2.,True),('reverse',np.r_[0.,volume(1.4,cur[1])],0.,False)]
def run(name,case,initial,add,opened,tie,dt=None,reference=False):
 z,lab,cur,fs,ext=setup(name,tie);N=len(cur);src=int(lab[1,1]) if name!='single_outlet' else 0;assert len(initial)==N
 pairs=sorted(fs);ex=sorted(ext)
 def req(v):
  h=np.array([stage(x,c) for x,c in zip(v,cur)]);q=np.zeros(N);out=0.
  for i,j in pairs:
   a,b=(i,j) if h[i]>=h[j] else (j,i)
   f=flow(h[a],h[b],fs[(i,j)]) if v[a]>0 else 0.;q[a]-=f;q[b]+=f
  if opened:
   for i in ex:
    f=flow(h[i],-1e9,ext[i]) if v[i]>0 else 0.;q[i]-=f;out+=f
  return np.r_[q,out]
 def state_modes(v):
  h=np.array([stage(x,c) for x,c in zip(v,cur)]);r=[]
  for i,j in pairs:
   crest=float(fs[(i,j)][:,0].min());a=h[i]>crest and v[i]>0;b=h[j]>crest and v[j]>0
   r.append('dual_wet' if a and b else 'one_side_spill' if a or b else 'closed')
  return r
 out=0.;vol=initial.copy();states=[];stats=[];maxerr=0.
 if reference:
  y=np.r_[vol,0.];states=[]
  for a,b,rate in [(0,pulse,add/pulse),(pulse,T,0.)]:
   def rhs(t,v):
    q=req(np.maximum(0,v[:N]));q[src]+=rate;return q
   tt=cp[(cp>=a)&(cp<=b)]
   sol=solve_ivp(rhs,(a,b),y,t_eval=tt,rtol=1e-10,atol=1e-12,max_step=.05)
   assert sol.success;states.extend(sol.y.T.tolist() if not states else sol.y.T.tolist()[1:]);y=sol.y[:,-1]
 else:
  states=[[*vol,0.]]
  for k in range(round(T/dt)):
   t=k*dt;a=add/pulse*max(0.,min(t+dt,pulse)-min(t,pulse));vol[src]+=a
   # two ordered half-sweeps, conservative backward implicit pair updates; first-order globally.
   for rev in (False,True):
    for i,j in (pairs[::-1] if rev else pairs):
     aa,bb=(i,j) if stage(vol[i],cur[i])>=stage(vol[j],cur[j]) else (j,i)
     q=implicit(vol[aa],vol[bb],cur[aa],cur[bb],fs[(i,j)],dt/2);vol[aa]-=q;vol[bb]+=q
    if opened:
     for i in (ex[::-1] if rev else ex):
      q=implicit(vol[i],0.,cur[i],None,ext[i],dt/2);vol[i]-=q;out+=q
   assert vol.min()>=-1e-12
   if (k+1)*dt%5<1e-8:states.append([*vol,out])
 a=np.array(states);expected=initial.sum()+add*np.minimum(cp/pulse,1)
 maxerr=float(abs(a.sum(axis=1)-expected).max()/max(1.,expected[-1]));assert maxerr<1e-9
 assert (opened or a[:,-1].max()==0) and a.min()>-1e-8
 for v in a:stats.append(state_modes(v[:N]))
 active_components=[]
 for v,modes in zip(a,stats):
  wet={i for i in range(N) if v[i]>1e-12};parent={i:i for i in wet}
  def root(i):
   while parent[i]!=i:i=parent[i]
   return i
  for (i,j),m in zip(pairs,modes):
   if m=='dual_wet' and i in wet and j in wet:
    x,y=root(i),root(j);parent[max(x,y)]=min(x,y)
  active_components.append([sorted(i for i in wet if root(i)==j) for j in sorted(set(root(i) for i in wet))])
 return dict(case=name,scenario=case,tie_policy=tie,dt_s=dt,reference=reference,open_boundary=opened,initial_m3=initial.tolist(),finite_input_m3=add,checkpoint_s=cp.tolist(),states_m3=states,interface_modes=stats,wet_connected_basin_ids=active_components,max_mass_relative=maxerr,min_volume_m3=float(a.min()),face_count=sum(len(x) for x in fs.values()),actual_qualified=False)
if __name__=='__main__':
 results=[]
 for name in ('single_outlet','two_basin_flat_sill','three_basin_saddles','drain_split'):
  for case,initial,add,opened in specs(name):
   print(name,case,flush=True)
   for tie in ('min','max'):
    r=run(name,case,initial,add,opened,tie,reference=True);results.append(r)
    for dt in (1.,.5,.25):
     x=run(name,case,initial,add,opened,tie,dt=dt);total=initial.sum()+add;x['max_checkpoint_L1_relative']=float(abs(np.array(x['states_m3'])-np.array(r['states_m3'])).sum(axis=1).max()/max(1.,total));results.append(x)
   dump('FINITE-DYNAMICS.json',results)
