from matched import *
def run(name,lab,sc,mode,n,tol):
 cfg=ref.SCENARIOS[sc];cur,src,ink,ini,arrays,ignored,critical=ref.setup(name,lab,mode,n,128 if mode=='truth' else 64,cfg['stock']);N=len(cur);I,Jj,Z,W,E,EZ,EW=arrays
 reserve=max(0.,old.prev.volume(ref.INTAKE,cur[ink]));scale=max(1.,cfg['stock']+cfg['pulse']);counts={'accepted':0,'rejected':0,'limit_cells':0};maxreserve=0.;minV=0.
 # One explicit conservative update; independent of adaptive ODE.
 def step(a,t,dt):
  v=a[:N].copy();out=a[-2];served=a[-1];add=cfg['pulse']/ref.pulse_t*max(0.,min(t+dt,ref.pulse_t)-min(t,ref.pulse_t));v[src]+=add
  h=np.array([old.prev.stage(x,c) for x,c in zip(v,cur)])
  if len(I):
   u=np.where(h[I]>=h[Jj],I,Jj);w=np.where(h[I]>=h[Jj],Jj,I);q=dt*old.K*W*np.maximum(h[u]-np.maximum(h[w],Z),0.)**1.5;q=np.where(v[u]>0,q,0.)
  else:u=w=np.array([],int);q=np.array([],float)
  f=dt*old.K*EW*np.maximum(h[E]-EZ,0.)**1.5 if cfg['opened'] else np.zeros(len(E));f=np.where(v[E]>0,f,0.)
  req=np.bincount(u,weights=q,minlength=N)+np.bincount(E,weights=f,minlength=N);fac=np.ones(N);pos=req>0;fac[pos]=np.minimum(1.,v[pos]/req[pos]);q*=fac[u];f*=fac[E]
  v+=np.bincount(w,weights=q,minlength=N)-np.bincount(u,weights=q,minlength=N)-np.bincount(E,weights=f,minlength=N);assert v.min()>-1e-8;mn=float(v.min());v=np.maximum(0,v)
  out+=float(f.sum());demand=cfg['demand']*max(0.,t+dt-max(t,ref.demand_start))
  qd=min(demand,dt*ref.COEFF*max(old.prev.stage(v[ink],cur[ink])-ref.INTAKE,0.),max(0.,v[ink]-reserve)) if demand>0 else 0.
  v[ink]-=qd;served+=qd;rv=max(0.,ref.INTAKE-old.prev.stage(v[ink],cur[ink])) if qd>0 else 0.
  return np.r_[v,out,served],int((fac<1-1e-12).sum()),rv,mn
 t=0.;x=np.r_[ini,0.,0.];states=[x.tolist()];dt=.125;local_max=0.;dtmin=1.;dtmax=0.
 for stop in ref.CP[1:]:
  while t<stop-1e-12:
   d=min(dt,stop-t);big,*_=step(x,t,d);mid,l1,r1,m1=step(x,t,d/2);small,l2,r2,m2=step(mid,t+d/2,d/2);err=float(abs(big-small).sum()/scale)
   if err>tol:
    counts['rejected']+=1;dt=d/2
    if dt<1e-7:raise RuntimeError('step below gate')
    continue
   counts['accepted']+=1;counts['limit_cells']+=l1+l2;maxreserve=max(maxreserve,r1,r2);minV=min(minV,m1,m2);local_max=max(local_max,err);dtmin=min(dtmin,d);dtmax=max(dtmax,d);x=small;t+=d
   dt=min(.125,d*2) if err<tol/4 else d
  t=stop;states.append(x.tolist())
 a=np.array(states);sup=cfg['stock']+cfg['pulse']*np.minimum(ref.CP/ref.pulse_t,1.);dem=cfg['demand']*np.maximum(ref.CP-ref.demand_start,0.)
 mass=float(abs(a.sum(axis=1)-sup).max()/scale);assert mass<1e-10 and maxreserve<1e-9 and np.max(a[:,-1]-dem)<1e-8
 return dict(case=name,scenario=sc,mode=mode,segments=n,local_tolerance=tol,max_accepted_local_error=local_max,min_dt_s=dtmin,max_dt_s=dtmax,mass_relative=mass,reserve_violation_m=maxreserve,minimum_preclamp_m3=minV,served_m3=float(a[-1,-1]),outlet_m3=float(a[-1,-2]),states_m3=states,**counts,actual_qualified=False)
if __name__=='__main__':
 opts=J(D/'PARTITION-CANDIDATES.json');rows=[]
 for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
  z=fixtures()[name];q=next(x for x in opts if x['case']==name and x['baseline']=='neutral' and x['method']=='protected_equal_size2')
  for tag,lab in [('fine',np.arange(z.size).reshape(z.shape)),('protected_equal_size2',np.array(q['labels']))]:
   for mode,n in [('truth',0),('linear',2)]:
    r=ref.run(name,lab,sc,mode,n,128 if mode=='truth' else 64,.05,1e-9);scale=r['stock_m3']+r['finite_input_m3']
    for tol in (1e-4,3e-5,1e-5):
     x=run(name,lab,sc,mode,n,tol);x.update(method=tag,max_checkpoint_L1_relative=float(abs(np.array(x['states_m3'])-np.array(r['states_m3'])).sum(axis=1).max()/max(1.,scale)));rows.append(x)
    dump('ADAPTIVE-FINITE.json',rows);print(name,tag,mode,len(rows),flush=True)
   x=run(name,lab,'dry_denial','truth',0,1e-5);x.update(method=tag,max_checkpoint_L1_relative=0.);assert x['served_m3']==x['outlet_m3']==0;rows.append(x)
   dump('ADAPTIVE-FINITE.json',rows)
