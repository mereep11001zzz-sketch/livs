from r22 import *
# Known small synthetic capacities, compared to an independent Python-loop RHS. No real source evidence.
def test_case(name,z,faces,ini,schedule,known=True,unknown_crest=False):
 z=np.array(z,float);ini=np.array(ini,float);N=len(z);input_total={}
 for st,en,k,rate in schedule:input_total[k]=input_total.get(k,0.)+(en-st)*rate
 fs=[dict(a=i,b=j,base_m=h,width_m=w) for i,j,h,w in faces];reach_fs=[dict(f,base_m=None) if unknown_crest and n==0 else f for n,f in enumerate(fs)];act,why=reachable(z,reach_fs,ini,input_total,known);excluded=sorted(set(range(N))-set(act));checkpoints=np.arange(0,41,5,dtype=float)
 def solve(active):
  active=list(active);idx={i:j for j,i in enumerate(active)};x=ini[active];states=[x.copy()];breaks=sorted(set(checkpoints)|{st for st,en,k,rate in schedule}|{en for st,en,k,rate in schedule});times=[0.];counts=0
  for lo,hi in zip(breaks[:-1],breaks[1:]):
   rates={i:sum(r for st,en,k,r in schedule if k==i and st<=lo<en) for i in active}
   def rhs(t,v):
    d=np.array([rates[i] for i in active]);h={i:z[i]+max(0.,v[idx[i]]) for i in active}
    for i,j,crest,width in faces:
     if i not in idx or j not in idx or width<=0:continue
     a,b=(i,j) if h[i]>=h[j] else (j,i);flux=ref.K*width*max(h[a]-max(h[b],crest),0.)**1.5 if v[idx[a]]>0 else 0.;d[idx[a]]-=flux;d[idx[b]]+=flux
    return d
   if active:
    s=solve_ivp(rhs,(lo,hi),x,rtol=1e-10,atol=1e-12,max_step=.05);assert s.success;x=s.y[:,-1];counts+=s.nfev
   states.append(x.copy());times.append(hi)
  a=np.zeros((len(checkpoints),N));a[:,active]=np.asarray([states[times.index(t)] for t in checkpoints]);return a,counts
 full,nfull=solve(range(N));cut,ncut=solve(act);water=np.array([sum(ini)+sum(max(0.,min(t,en)-st)*r for st,en,k,r in schedule) for t in checkpoints]);err=float(abs(full-cut).sum(axis=1).max());mass=float(abs(cut.sum(axis=1)-water).max());assert err<1e-7 and mass<1e-7 and cut.min()>-1e-7
 # Independent reachability check: count withheld cells and verify exactly dry in full. No admissible hidden stock or source.
 assert not excluded or np.max(abs(full[:,excluded]))==0
 return dict(case=name,initial_m3=ini.tolist(),schedule=schedule,faces=fs,known_input=known,unknown_crest=unknown_crest,active=act.tolist(),excluded=excluded,full_states_m3=full.tolist(),pruned_states_m3=cut.tolist(),full_nfev=nfull,pruned_nfev=ncut,max_error_m3=err,mass_error_m3=mass,**why,actual_qualified=False)
if __name__=='__main__':
 cases=[('zero_source',[0,0,0],[(0,1,0,1),(1,2,0,1)],[0,0,0],[],True,False),('strict_barrier',[0,0,0,0],[(0,1,0,1),(1,2,5,1),(2,3,0,1)],[1,0,0,0],[],True,False),('exact_crest',[0,0,0],[(0,1,1,1),(1,2,0,1)],[1,0,0],[],True,False),('positive_width',[0,0,0],[(0,1,0,0),(1,2,0,1)],[1,0,0],[],True,False),('delayed_open',[0,0,0,0],[(0,1,0,1),(1,2,5,1),(2,3,0,1)],[0,0,0,0],[(20,25,3,.2)],True,False),('unknown_future_source',[0,0,0,0],[(0,1,0,1),(1,2,5,1),(2,3,0,1)],[0,0,0,0],[(20,25,3,.2)],False,False),('unknown_crest',[0,0,0,0],[(0,1,0,1),(1,2,5,1),(2,3,0,1)],[1,0,0,0],[],True,True),('future_crossing',[0,0,0],[(0,1,1,1),(1,2,0,1)],[0,0,0],[(20,25,0,.5)],True,False)]
 rows=[test_case(*x) for x in cases];dump('REACHABILITY-CONTROLS.json',rows)
 # Negative: an unlabeled late source would be illegally eliminated by an initial-stock-only policy.
 late=next(x for x in rows if x['case']=='delayed_open');bad,why=reachable(np.zeros(4),late['faces'],np.zeros(4),{},True);assert len(bad)==0 and sum(late['full_states_m3'][-1])>0.99
 # Initial observation can miss future defect; coarse 2-cell group receiving one-cell delayed input. At t<20 equal states/rates; at 20+, full derivative L1 mismatch = input rate (.2), first budget .005 reached at t=20.025 approximately; exact integration of defect with conservative flow at equal reconstructed heights gives constant .2 during pulse.
 pulse=.2;budget=.005;switch=20+budget/pulse;late_controls=[dict(case='unknown_late_input_initial_only',initial_zero=True,unsafe_active_cells=bad.tolist(),correct_active_cells=late['active'],omitted_final_water_m3=float(sum(late['full_states_m3'][-1])),unsafe_false_denial=True,corrected=True,actual_qualified=False),dict(case='delayed_group_residual',initial_defect_m3_per_s=0.,event_s=switch,next_checkpoint_s=25.,later_checkpoint_defect_m3=pulse*5,continuous_budget_m3=budget,checkpoint_only_late=True,actual_qualified=False)]
 for x in load(P/'ONLINE-CASES.json'):
  if x['trigger_s'] is not None:late_controls.append(dict(case=x['case'],scenario=x['scenario'],mode=x['mode'],segments=x['segments'],event_s=x['trigger_s'],next_checkpoint_s=5.,delay_s=5-x['trigger_s'],checkpoint_only_late=True,actual_qualified=False))
 dump('LATE-SWITCH-CONTROLS.json',late_controls);print('8 finite reachability and 15 late controls')
