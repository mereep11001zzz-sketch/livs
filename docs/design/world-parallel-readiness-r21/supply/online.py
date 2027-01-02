from r21 import *
def online(name,lab,scenario,mode,n,step=.1,rtol=1e-9):
 z=ref.fixtures()[name];ids=lab.ravel();N=int(ids.max())+1;counts=np.bincount(ids);assert all(len(set(z.ravel()[ids==k]))==1 for k in range(N));weights=1/counts[ids];cf,ini,critical=rhs(name,lab,scenario,mode,n);ff,_,_=rhs(name,np.arange(z.size).reshape(z.shape),scenario,mode,n);assert critical==0
 c=ref.SCENARIOS[scenario];scale=max(1.,c['stock']+c['pulse']);budget=.5*min(G['matched_checkpoint_L1_relative_max']*scale,G['matched_service_checkpoint_abs_m3_max']);v=np.r_[ini,0.,0.,0.];fine=False;trigger=None;tra=[[]];evals=0
 def lift(v):return np.r_[v[:N][ids]*weights,v[N:N+2]]
 states=[lift(v).tolist()];defect=[0.];time=0.
 for stop in ref.CP[1:]:
  rate=c['pulse']/10 if time<10 else 0.;dem=c['demand'] if time>=5 else 0.
  if not fine:
   def f(t,x):
    d=cf(x,rate,dem);return np.r_[d,abs(ff(lift(x),rate,dem)-lift(d)).sum()]
   def ev(t,x):return x[-1]-budget
   ev.terminal=True;ev.direction=1
   s=solve_ivp(f,(time,stop),v,events=ev,max_step=step,rtol=rtol,atol=rtol*.01);assert s.success;evals+=s.nfev;v=s.y[:,-1];time=float(s.t[-1]);
   if len(s.t_events[0]):
    trigger=time;fine=True;v=np.r_[lift(v),v[-1]]
  if fine and time<stop-1e-12:
   s=solve_ivp(lambda t,x:np.r_[ff(x,rate,dem),0.],(time,stop),v,max_step=step,rtol=rtol,atol=rtol*.01);assert s.success;evals+=s.nfev;v=s.y[:,-1]
  time=float(stop);states.append((v[:-1] if fine else lift(v)).tolist());defect.append(float(v[-1]))
 a=np.asarray(states);sup=c['stock']+c['pulse']*np.minimum(ref.CP/10,1.);demand=c['demand']*np.maximum(ref.CP-5,0.);mass=float(np.max(abs(a.sum(axis=1)-sup))/scale);assert mass<G['mass_relative_max'] and a.min()>-1e-7 and np.max(a[:,-1]-demand)<G['demand_overshoot_m3_max'];return dict(case=name,scenario=scenario,mode=mode,segments=n,stock_nodes=N,fine_nodes=z.size,trigger_s=trigger,defect_budget_m3=budget,defect_m3=defect,states_m3=states,mass_relative=mass,nfev=evals,min_storage_m3=float(a.min()),demand_overshoot_m3=float(np.max(a[:,-1]-demand)),actual_qualified=False)
if __name__=='__main__':
 refs=load(P/'FINE-MATCHED-REFERENCE.json');opts=load(P/'PARTITION-CANDIDATES.json');rows=[];aud=[]
 for name in ('two_basin_flat_sill','drain_split','three_basin_saddles','single_outlet'):
  q=next(x for x in opts if x['case']==name and x['method']=='protected_equal_size2' and x['baseline'] in ('neutral','fixed'));lab=np.asarray(q['labels']);scens=[('dry_denial','truth',0),('closed_demand','truth',0),('high_stock','truth',0)]
  if name in ('two_basin_flat_sill','drain_split'):scens.extend([( 'limited_demand' if name=='two_basin_flat_sill' else 'high_stock',m,n) for m,n in [('truth',0),('linear',2),('linear',8)] if not(name=='drain_split' and m=='truth')])
  if '--quick' in sys.argv:scens=scens[:1]
  for sc,mode,n in scens:
   r=next(x for x in refs if (x['case'],x['scenario'],x['mode'],x['segments'])==(name,sc,mode,n));a=online(name,lab,sc,mode,n);b=online(name,lab,sc,mode,n,.05,1e-10);ar=np.array(a['states_m3']);br=np.array(b['states_m3']);t=np.array(r['states_m3']);err=np.abs(ar-t).sum(axis=1);srv=np.abs(ar[:,-1]-t[:,-1]);scale=max(1.,r['stock_m3']+r['finite_input_m3']);passed=err.max()/scale<=G['matched_checkpoint_L1_relative_max'] and srv.max()<=G['matched_service_checkpoint_abs_m3_max'];a.update(independent_tighter=b,matched_full_error_m3=err.tolist(),matched_service_error_m3=srv.tolist(),full_gate_pass=bool(passed));rows.append(a);aud.append(dict(case=name,scenario=sc,mode=mode,segments=n,trigger_s=a['trigger_s'],tight_trigger_s=b['trigger_s'],max_defect_m3=max(a['defect_m3']),max_full_L1_m3=float(err.max()),max_service_error_m3=float(srv.max()),max_tighter_difference_m3=float(np.abs(ar-br).sum(axis=1).max()),full_gate_pass=passed,mass_relative=a['mass_relative'],actual_qualified=False));dump('ONLINE-CASES.json',rows);table('ONLINE-AUDIT.tsv',aud);print(len(rows),name,sc,mode,a['trigger_s'],passed,flush=True)
