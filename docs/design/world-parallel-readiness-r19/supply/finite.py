from routing import *
# Independent explicit finite-stock transfer. Water to outlet and neighbors shares donor budget.
# Withdrawal occurs from remaining stock, preserving known synthetic intake reserve.
def stage_fast(v,c):return np.array([prev.stage(x,q) for x,q in zip(v,c)])
def finite(name,lab,scenario,mode,n,dt,ref=64):
 c=SCENARIOS[scenario];cur,src,ink,ini,aa,ignored,critical=setup(name,lab,mode,n,ref,c['stock']);N=len(cur);I,Jj,Z,W,E,EZ,EW=aa
 v=ini.copy();out=served=0.;states=[[*v,0.,0.]];limited=0;maxreserve=0.;minV=0.;mass_err=0.
 vreserve=max(0.,prev.volume(INTAKE,cur[ink])) # np.interp below bed returns0
 for k in range(round(T/dt)):
  t=k*dt;add=c['pulse']/pulse_t*max(0.,min(t+dt,pulse_t)-min(t,pulse_t));v[src]+=add;h=stage_fast(v,cur)
  if len(I):
   u=np.where(h[I]>=h[Jj],I,Jj);w=np.where(h[I]>=h[Jj],Jj,I);q=dt*K*W*np.maximum(h[u]-np.maximum(h[w],Z),0.)**1.5;q=np.where(v[u]>0,q,0.)
  else:u=w=np.array([],int);q=np.array([],float)
  f=dt*K*EW*np.maximum(h[E]-EZ,0.)**1.5 if c['opened'] else np.zeros(len(E));f=np.where(v[E]>0,f,0.)
  req=np.bincount(u,weights=q,minlength=N)+np.bincount(E,weights=f,minlength=N);fac=np.ones(N);pos=req>0;fac[pos]=np.minimum(1.,v[pos]/req[pos]);limited+=int((fac<1-1e-12).sum());q*=fac[u];f*=fac[E]
  v+=np.bincount(w,weights=q,minlength=N)-np.bincount(u,weights=q,minlength=N)-np.bincount(E,weights=f,minlength=N);out+=float(f.sum())
  minV=min(minV,float(v.min()));assert v.min()>-1e-8;v=np.maximum(v,0)
  dem=c['demand']*max(0.,t+dt-max(t,demand_start))
  qd=min(dem,dt*COEFF*max(prev.stage(v[ink],cur[ink])-INTAKE,0.),max(0.,v[ink]-vreserve)) if dem>0 else 0.
  v[ink]-=qd;served+=qd
  if qd>0:maxreserve=max(maxreserve,INTAKE-prev.stage(v[ink],cur[ink]))
  if (k+1)*dt%5<1e-8:states.append([*v,out,served])
 a=np.array(states);sup=c['stock']+c['pulse']*np.minimum(CP/pulse_t,1.);dem=c['demand']*np.maximum(CP-demand_start,0.)
 err=float(abs(a.sum(axis=1)-sup).max()/max(1.,sup[-1]));assert err<1e-10 and maxreserve<1e-9 and np.max(a[:,-1]-dem)<1e-8
 return dict(case=name,scenario=scenario,mode=mode,segments=n,dt_s=dt,served_m3=float(a[-1,-1]),outlet_m3=float(a[-1,-2]),unmet_m3=float(dem[-1]-a[-1,-1]),mass_relative=err,minimum_preclamp_m3=minV,reserve_violation_m=maxreserve,limited_cells_steps=limited,states_m3=states,actual_qualified=False)
if __name__=='__main__':
 rows=[]
 # Only finite representative physics and negative controls; all actual withheld.
 for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
  z=fixtures()[name];cell=np.arange(z.size).reshape(z.shape);opts=J(P/'PARTITION-CANDIDATES.json');neutral=np.array(next(x for x in opts if x['case']==name and x['partition']=='neutral')['labels'])
  for tag,lab in [('cellwise',cell),('neutral',neutral)]:
   for mode,n in [('truth',0),('linear',2),('linear',8)]:
    ref0=run(name,lab,sc,mode,n,64,.05,1e-9);scale=ref0['stock_m3']+ref0['finite_input_m3']
    for dt in (.125,.0625,.03125):
     x=finite(name,lab,sc,mode,n,dt);x['partition']=tag;x['max_checkpoint_L1_relative']=float(abs(np.array(x['states_m3'])-np.array(ref0['states_m3'])).sum(axis=1).max()/max(1.,scale));rows.append(x)
   for mode,n in [('truth',0),('lower',2),('upper',2)]:
    x=finite(name,lab,'dry_denial',mode,n,.125);x['partition']=tag;assert x['served_m3']==x['outlet_m3']==0;x['max_checkpoint_L1_relative']=0.;rows.append(x)
   dump('FINITE-FACE-WITHDRAWAL.json',rows);print(name,tag,len(rows),flush=True)
