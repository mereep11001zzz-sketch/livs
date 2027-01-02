from dynamics import *
def mid_transfer(a,b,ca,cb,f,dt):
 if a<=0 or dt<=0 or not len(f):return 0.
 crest=float(f[:,0].min());h0=stage(a,ca);hb=stage(b,cb) if cb is not None else -1e9
 if h0<=max(hb,crest):return 0.
 def head(q):return stage(a-q,ca)-max(crest,stage(b+q,cb) if cb is not None else -1e9)
 # terminal equilibrium upper bound; enforce no new reversed face head.
 if head(a)>=0:cap=a
 else:
  l=0.;u=a
  for _ in range(42):
   m=(l+u)/2
   if head(m)>0:l=m
   else:u=m
  cap=l
 def res(q):return q-dt*flow(stage(a-q/2,ca),stage(b+q/2,cb) if cb is not None else -1e9,f)
 if res(cap)<=0:return cap
 l=0.;u=cap
 for _ in range(42):
  m=(l+u)/2
  if res(m)>0:u=m
  else:l=m
 return (l+u)/2
def simulate(name,case,initial,add,opened,tie,dt):
 z,lab,cur,fs,ext=setup(name,tie);N=len(cur);src=int(lab[1,1]) if name!='single_outlet' else 0
 ops=[('pair',i,j) for i,j in sorted(fs)]+[('out',i,-1) for i in sorted(ext) if opened]
 v=initial.copy();out=0.;states=[[*v,0.]]
 for k in range(round(T/dt)):
  t=k*dt;gain=add/pulse*max(0.,min(t+dt,pulse)-min(t,pulse));v[src]+=gain/2
  for order in (ops,ops[::-1]):
   for typ,i,j in order:
    if typ=='pair':
     a,b=(i,j) if stage(v[i],cur[i])>=stage(v[j],cur[j]) else (j,i)
     q=mid_transfer(v[a],v[b],cur[a],cur[b],fs[(i,j)],dt/2);v[a]-=q;v[b]+=q
    else:q=mid_transfer(v[i],0.,cur[i],None,ext[i],dt/2);v[i]-=q;out+=q
  v[src]+=gain/2;assert v.min()>=-1e-12
  if (k+1)*dt%5<1e-8:states.append([*v,out])
 a=np.array(states);expect=initial.sum()+add*np.minimum(cp/pulse,1.)
 err=float(abs(a.sum(axis=1)-expect).max()/max(1.,expect[-1]));assert err<1e-9
 return dict(case=name,scenario=case,tie_policy=tie,dt_s=dt,states_m3=states,mass_relative=err,actual_qualified=False)
if __name__=='__main__':
 prior=J(D/'FINITE-DYNAMICS.json');out=[]
 # all scenarios and both partitions, compare assembled update using matched input and reference
 for name in ('single_outlet','two_basin_flat_sill','three_basin_saddles','drain_split'):
  for case,ini,add,opened in specs(name):
   print(name,case,flush=True)
   for tie in ('min','max'):
    ref=next(x for x in prior if x['case']==name and x['scenario']==case and x['tie_policy']==tie and x['reference'])
    for dt in (1.,.5,.25):
     x=simulate(name,case,ini,add,opened,tie,dt);total=ini.sum()+add;refv=np.array(ref['states_m3'])
     x['max_checkpoint_L1_relative']=float(abs(np.array(x['states_m3'])-refv).sum(axis=1).max()/max(1.,total))
     be=next(y for y in prior if y['case']==name and y['scenario']==case and y['tie_policy']==tie and y['dt_s']==dt);x['prior_backward_implicit_L1_relative']=be['max_checkpoint_L1_relative'];out.append(x)
   dump('MIDPOINT-DYNAMICS.json',out)
