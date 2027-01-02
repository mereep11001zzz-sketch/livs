from audit import *
# Independent convex dual lower bound: any nonnegative inequality multipliers and free equality multiplier provide valid lower bound.
# Evaluate objective and stationarity directly from unconstrained Lagrangian minimizer, not optimizer's active-set factorization.
def dual_cert(p,x,primary):
 mask=p['ub']>0;A=p['A'][:,mask];b=p['b'];H=p['H'][mask];q=p['q'][mask];s=p['service'][mask];u=p['ub'][mask];x=x[mask];n=len(x);AA=np.vstack([A,np.eye(n),-np.eye(n)]);bb=np.r_[b,u,np.zeros(n)];active=abs(AA@x-bb)<2e-7;A1=AA[active];b1=bb[active];C=np.vstack([A1,s[None,:],-s[None,:]]);dd=np.r_[b1,primary,-primary];grad=H*x+q;lam,res=nnls(C.T,-grad,maxiter=max(300,10*len(C)));h=q+C.T@lam;dual=float(p['const']-lam@dd-.5*np.dot(h/H,h));primal=float(p['const']+.5*np.dot(H*x,x)+q@x);gap=primal-dual;comp=float(np.max(abs(lam*(C@x-dd)),initial=0.));assert abs(gap)<1e-7 and res<1e-5 and comp<1e-7;return dict(primal_objective=primal,dual_lower_bound=dual,duality_gap=gap,stationarity=float(res),max_complementarity=comp,active_constraints=len(C),actual_qualified=False)
def pending_at(m,r,t):
 p=[]
 for seg in r['segments']:
  if seg['a']>=t:break
  lo=seg['a'];hi=min(seg['b'],t)
  for rate,(u,v,c,tau) in zip(seg['sent_rate_m3_s'],m['E']):
   if rate>0 and hi+DELAY>t:p.append((lo+DELAY,hi+DELAY,v,rate))
 return p
if __name__=='__main__':
 rows=[];rall=load(D/'DYNAMICS.json')
 for name in ('normal','outage','demand_change','irregular_outage','interrupted_storage'):
  m=old.model(name)
  for off in (True,False):
   r=next(x for x in rall if x['case']==name and x['planner_tick']==100 and x['offline']==off);times=[0]
   if not off and name in ('irregular_outage','interrupted_storage'):times.extend([660,1430])
   for t in times:
    stock,_,_=sample(m,r,t);pending=pending_at(m,r,t);ca,de=old.rates(m,t);b=END if off else min(END,t+4*HZ);p=construct(m,stock,pending,t,b,100,ca,de,off);x,info=optimize(p);assert info['secondary_status']=='qp_pass';cert=dual_cert(p,x,info['primary_m3']);rows.append(dict(case=name,offline=off,event_tick=t,primary_m3=info['primary_m3'],**cert));dump('DUAL-CERTIFICATES.json',rows);print(name,off,t,cert['duality_gap'],flush=True)
