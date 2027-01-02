from r26 import *
# Independent analytic resource allocation: proportional fulfillment for quadratic relative deficit with shared finite budget and caps.
def fairness(d,available,upper=None):
 d=np.asarray(d,float);u=d.copy() if upper is None else np.asarray(upper,float);opt=min(available,float(u.sum()));lo=0.;hi=1.
 for _ in range(100):
  mid=(lo+hi)/2
  if np.minimum(u,d*mid).sum()<opt:lo=mid
  else:hi=mid
 return np.minimum(u,d*(lo+hi)/2),opt

def p_fair(d,available,u=None):
 d=np.asarray(d,float);u=d.copy() if u is None else np.asarray(u,float);return dict(size=len(d),ub=u,A=np.ones((1,len(d))),b=np.array([available]),service=np.ones(len(d)),H=2/np.maximum(d,1e-9),q=np.where(d>0,-2.,0.),const=float(d.sum()))
if __name__=='__main__':
 rows=[]
 for name,d,v,u in [('equal',[1,1],1,None),('unequal',[1,2],1.5,None),('three',[.5,1,2],1.75,None),('saturated',[1,2],2.5,None),('finite_zero',[1,2],0,None),('zero_demand',[0,2],1,None),('capped',[1,2],1.5,[.2,2]),('cap_all',[1,2],3,[.2,.5])]:
  p=p_fair(d,v,u);x,info=optimize(p);ref,total=fairness(d,v,u);err=float(abs(x-ref).max());assert err<1e-7 and abs(x.sum()-total)<1e-7 and not info['secondary_status'].startswith('qp_failed');rows.append(dict(case=name,demand=d,available=v,upper=u,analytic_solution=ref.tolist(),qp_solution=x.tolist(),max_error=err,primary_expected=total,**info,actual_qualified=False))
 # Independent parallel pipe flow norm: equality q0+q1=1, cost q0²/c0+q1²/c1 yields ratio c0:c1.
 p=dict(size=2,ub=np.array([1.,4.]),A=np.array([[1.,1.],[-1.,-1.]]),b=np.array([1.,-1.]),service=np.zeros(2),H=np.array([.02,.005]),q=np.zeros(2),const=0.);x,info=optimize(p);err=float(abs(x-np.array([.2,.8])).max());assert err<1e-7 and info['secondary_status']=='qp_pass';rows.append(dict(case='parallel_route_norm',analytic_solution=[.2,.8],qp_solution=x.tolist(),max_error=err,**info,actual_qualified=False));dump('ANALYTIC-CONTROLS.json',rows)
 # Independent small exhaustive lattice reference for primary and secondary. Grid permits analytic optimum exactly.
 lat=[]
 for d,available in [([1,1],1),([1,2],1.5),([.5,1],.75)]:
  p=p_fair(d,available);x,info=optimize(p);best=None;bestx=None
  for a in np.arange(0,d[0]+.0001,.05):
   for b in np.arange(0,d[1]+.0001,.05):
    if a+b>available+1e-10:continue
    f=sum((np.array(d)-[a,b])**2/np.array(d));key=(-round(a+b,8),round(float(f),10))
    if best is None or key<best:best=key;bestx=[float(a),float(b)]
  e=float(abs(x-np.array(bestx)).max());assert e<1e-7;lat.append(dict(demand=d,available=available,enumeration_solution=bestx,qp_solution=x.tolist(),max_error=e,actual_qualified=False))
 dump('LATTICE-CONTROLS.json',lat)
 # Unsafe weighted objective can trade primary water for nicer secondary value; fixed primary must retain all feasible water.
 p=p_fair([1,1],1);p['H']*=100;p['q']*=.01;x,info=optimize(p);assert abs(x.sum()-1)<1e-8;unsafe=np.minimum(p['ub'],-p['q']/p['H']);dump('NEGATIVE-CONTROLS.json',[dict(case='weighted_objective_sacrifices_primary',unconstrained_secondary_service_m3=float(unsafe.sum()),locked_primary_service_m3=float(x.sum()),rejected=True,actual_qualified=False),dict(case='zero_water_no_fairness_creation',served_m3=next(q['primary_expected'] for q in rows if q['case']=='finite_zero'),rejected=True,actual_qualified=False)])
 # Reorder redundant physical storage constraints and add exact duplicates; independent unique minimizer cannot depend on row order.
 m=old.model('outage');cap,dem=old.rates(m,0);p=construct(m,m['initial'],[],0,4*HZ,100,cap,dem,False);x,a=optimize(p);rng=np.random.default_rng(26);per=rng.permutation(len(p['A']));q=dict(p,A=np.r_[p['A'][per],p['A'][:10]],b=np.r_[p['b'][per],p['b'][:10]]);y,b=optimize(q);e=float(abs(x-y).max());assert e<1e-7 and a['secondary_status']=='qp_pass' and b['secondary_status']=='qp_pass';dump('ROW-ORDER-CONTROL.json',dict(max_rate_error_m3_s=e,primary_difference_m3=abs(a['primary_m3']-b['primary_m3']),original=a,reordered=b,actual_qualified=False));print('9 analytic, 3 independent lattice, 2 negatives, row order',flush=True)
