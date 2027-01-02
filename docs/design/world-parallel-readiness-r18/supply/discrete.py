from routing import *
# Independent bounded transfer integration: finite midpoint transfer over positive face.
def transfer(a,b,ca,cb,f,dt,withdraw=None):
 if a<=0 or dt<=0 or (withdraw is not None and withdraw<=0):return 0.
 def ha(q):return stage(a-q,ca)
 def hb(q):return stage(b+q,cb) if cb is not None else -1e9
 crest=INTAKE if withdraw is not None else float(f[:,0].min())
 def head(q):return ha(q)-max(crest,hb(q))
 if head(0)<=0:return 0.
 if head(a)>=0:cap=a
 else:
  lo=0.;hi=a
  for _ in range(36):
   q=(lo+hi)/2
   if head(q)>0:lo=q
   else:hi=q
  cap=lo
 if withdraw is not None:cap=min(cap,dt*withdraw)
 def rate(q):
  h=stage(a-q/2,ca)
  if withdraw is not None:return min(withdraw,COEFF*max(h-INTAKE,0.))
  hh=stage(b+q/2,cb) if cb is not None else -1e9
  return float(K*np.sum(f[:,1]*np.maximum(h-np.maximum(hh,f[:,0]),0.)**1.5))
 if cap<=dt*rate(cap):return cap
 lo=0.;hi=cap
 for _ in range(36):
  q=(lo+hi)/2
  if q>dt*rate(q):hi=q
  else:lo=q
 return (lo+hi)/2
def run(z,lab,name,scenario,dt,policy='balanced'):
 conf=SCENARIOS[scenario];cur,fs,ext,src,ink,ini=make(z,lab,name,conf['stock']);v=ini.copy();N=len(cur)
 ops=[('pair',i,j) for i,j in sorted(fs)]+[('out',i,-1) for i in sorted(ext) if conf['opened']]+[('withdraw',ink,-1)]
 if policy=='withdraw_first':ops=[ops[-1],*ops[:-1]]
 out=served=inputs=0.;states=[[*v,0.,0.]];reserve_viol=0.
 for k in range(round(T/dt)):
  t=k*dt;gain=conf['pulse']/pulse_t*max(0.,min(t+dt,pulse_t)-min(t,pulse_t))
  demand=conf['demand'] if t>=demand_start else 0.
  v[src]+=gain/2;inputs+=gain
  for oo in (ops,ops[::-1]):
   for kind,i,j in oo:
    if kind=='pair':
     a,b=(i,j) if stage(v[i],cur[i])>=stage(v[j],cur[j]) else (j,i)
     q=transfer(v[a],v[b],cur[a],cur[b],fs[(i,j)],dt/2);v[a]-=q;v[b]+=q
    elif kind=='out':
     q=transfer(v[i],0.,cur[i],None,ext[i],dt/2);v[i]-=q;out+=q
    else:
     q=transfer(v[i],0.,cur[i],None,None,dt/2,demand);v[i]-=q;served+=q
     # Only withdrawal itself is forbidden to lower stage beneath intake. Other outflows may.
     if q>1e-12:reserve_viol=max(reserve_viol,INTAKE-stage(v[i],cur[i]))
  v[src]+=gain/2
  assert v.min()>-1e-10
  if (k+1)*dt%5<1e-8:states.append([*v,out,served])
 a=np.array(states);sup=conf['stock']+conf['pulse']*np.minimum(CP/pulse_t,1.);dem=conf['demand']*np.maximum(CP-demand_start,0.)
 err=float(abs(a.sum(axis=1)-sup).max()/max(1.,sup[-1]));assert err<1e-9 and a.min()>-1e-8 and reserve_viol<1e-9 and np.max(a[:,-1]-dem)<1e-8
 return dict(case=name,scenario=scenario,dt_s=dt,policy=policy,served_m3=float(a[-1,-1]),outlet_m3=float(a[-1,-2]),storage_m3=float(a[-1,:N].sum()),demand_m3=float(dem[-1]),shortage_m3=float(dem[-1]-a[-1,-1]),max_mass_relative=err,reserve_violation_m=float(reserve_viol),states_m3=states,actual_qualified=False)
if __name__=='__main__':
 p=J(D/'PARTITION-CANDIDATES.json');ref=J(D/'ENSEMBLE-ROUTING.json');r=[]
 for q in p:
  if q['partition'] not in ('00000','11111','neutral','fixed'):continue
  name=q['case'];lab=np.array(q['labels']);tag=q['partition'];z=fixtures()[name]
  for s in ('limited_demand','high_stock','dry_denial','closed_demand'):
   a=next(x for x in ref if x['case']==name and x['partition']==tag and x['scenario']==s)
   for dt in (1.,.5,.25):
    x=run(z,lab,name,s,dt);x['partition']=tag;scale=a['stock_m3']+a['finite_input_m3'];x['max_checkpoint_L1_relative']=float(abs(np.asarray(x['states_m3'])-np.asarray(a['states_m3'])).sum(axis=1).max()/max(1.,scale));r.append(x)
   if s in ('limited_demand','high_stock'):
    x=run(z,lab,name,s,.5,'withdraw_first');x['partition']=tag;scale=a['stock_m3']+a['finite_input_m3'];x['max_checkpoint_L1_relative']=float(abs(np.asarray(x['states_m3'])-np.asarray(a['states_m3'])).sum(axis=1).max()/max(1.,scale));r.append(x)
  dump('DISCRETE-WITHDRAWAL.json',r);print(name,tag,len(r),flush=True)
