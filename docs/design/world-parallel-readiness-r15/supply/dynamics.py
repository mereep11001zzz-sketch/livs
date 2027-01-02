from model import *
import time
COEF=np.sqrt(2*9.81)*(2/3)**1.5
edges=shared_edges();I=np.array([x[0] for x in edges]);K=np.array([x[1] for x in edges]);M=len(I);outlet=7 # x=3,y=1
def boundary(name,mode,n=128):
 edge,_=obs(name,4)
 if mode=='corner_fan':edge=edge[:,:,[0,-1]]
 t=(np.arange(n)+.5)/n;x,y=orig[outlet]
 return terrain(name,x+1+0*t,y+t) if mode=='truth' else np.interp(t,np.linspace(0,1,edge.shape[-1]),edge[outlet,3])
def flux_integral(hi,lo,profile):
 # independent midpoint quadrature; known synthetic physical surrogate, no real qualification.
 return COEF*L*np.maximum(hi[:,None]-np.maximum(lo[:,None],profile),0)**1.5
def simulate(name,mode,dt,closed=False,empty=False,n=128,knots=512,steps=128,initial_water=20000.,input_rate=20.):
 z=sample(name,mode,n);h,V=curve(z,knots);ed=profile(name,mode,steps);ep=boundary(name,mode,steps)
 q=np.zeros(N);q[5]=0 if empty else initial_water;initial=float(q.sum());inp=out=0.;maxres=0.;limited=0;wet_limited=0;dry_limited=0;limited_volume=0.;minV=0.;log=[]
 ts=np.arange(0,1800,dt);assert abs(len(ts)*dt-1800)<1e-8
 for i,t in enumerate(ts):
  f=0 if empty else input_rate*max(0.,min(t+dt,600)-min(t,600));q[4]+=f;inp+=f
  Hh=invert(q,h,V);a=Hh[I]>=Hh[K];u=np.where(a,I,K);v=np.where(a,K,I);amount=flux_integral(Hh[u],Hh[v],ed).mean(axis=1)*dt
  drain=0 if closed else COEF*L*np.maximum(Hh[outlet]-ep,0)**1.5;drain=0 if closed else float(np.mean(drain))*dt
  requested=np.bincount(u,weights=amount,minlength=N);requested[outlet]+=drain
  fac=np.ones(N);pos=requested>0;fac[pos]=np.minimum(1,q[pos]/requested[pos]);limited+=int((fac<1-1e-12).sum());wet_limited+=int(((fac<1-1e-12)&(q>1e-8)).sum());dry_limited+=int(((fac<1-1e-12)&(q<=1e-8)).sum());limited_volume+=float(np.sum(requested*(1-fac)))
  amount*=fac[u];drain*=fac[outlet];q+=np.bincount(v,weights=amount,minlength=N)-np.bincount(u,weights=amount,minlength=N);q[outlet]-=drain
  minV=min(minV,float(q.min()));assert minV>-1e-8;q=np.maximum(q,0);out+=drain
  res=abs(float(q.sum())+out-initial-inp);maxres=max(maxres,res/max(1,initial+inp))
  if (i+1)*dt%300<1e-8:log.append(dict(t_s=(i+1)*dt,input_m3=inp,outflow_m3=out,storage_m3=float(q.sum()),mass_error_m3=res,volumes_m3=q.tolist()))
 assert maxres<1e-10 and out<=initial+inp+1e-8 and (not closed or out==0)
 return dict(terrain=name,mode=mode,dt_s=dt,closed=closed,empty=empty,mesh=n,curve_knots=knots,edge_samples=steps,initial_m3=initial,input_m3=inp,outflow_m3=out,end_storage_m3=float(q.sum()),max_relative_mass_error=maxres,min_volume_m3=minV,limiter_cells_steps=limited,wet_limiter_cells_steps=wet_limited,dry_limiter_cells_steps=dry_limited,requested_but_untransferred_m3=limited_volume,final_volume_m3=q.tolist(),log=log,actual_qualified=False)
if __name__=='__main__':
 rows=[]
 for name in ['straight_valley','sinuous_river','reservoir_sill','hidden_river']:
  # independent truth mesh and time refinement: 256 sample + fine dt; baseline 128.
  cases=[('truth',2,128,512,64),('truth',2,128,512,128),('truth',1,128,512,128),('truth',.5,128,512,128),('truth',.5,256,512,128),('truth',.5,256,1024,128)]
  cases += [(mode,dt,128,512,128) for mode in ('corner_fan','edge_fan','coons') for dt in (2,1)]
  for m,dt,n,k,e in cases:
   t=time.monotonic();x=simulate(name,m,dt,n=n,knots=k,steps=e);rows.append(x);print(name,m,dt,'elapsed',round(time.monotonic()-t,2),flush=True);dump('DYNAMIC-RESULTS.json',rows)
 for name,m,dt,closed,empty in [('reservoir_sill','truth',1,True,False),('reservoir_sill','coons',1,True,False),('sinuous_river','truth',1,False,True),('sinuous_river','coons',1,False,True)]:
  rows.append(simulate(name,m,dt,closed,empty));dump('DYNAMIC-RESULTS.json',rows)
