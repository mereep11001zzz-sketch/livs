"""Unchanged R12 operator logic, instrumentation only via call boundaries."""
import json,numpy as np, pathlib
from sectional import setup,deposit,growth_apply
def edge(B,f0,delta):
 m,D,V=setup(B);M=m[-1];N=np.zeros((2,1,B));ov=np.zeros((2,1,2))
 deposit(N[1,0],ov[1,0],1.,f0*M,m)
 initial=N.copy();ledger=np.zeros(13)
 growth_apply(N,ov,m,D,1,np.ones(B,dtype=np.bool_),np.array([delta*M]),ledger)
 return dict(B=B,initial_mass_ratio=f0,increment_ratio=delta,top_count=float(initial[1,0,-1]),top_branch_ratio=float(1+delta*M*D[1,-1]/(initial[1,0]*D[1]).sum()/M),r12_overflow=float(ov[1,0,0]/M),r12_overflow_fraction=float(ov[1,0,0]/(M*(f0+delta))),exact_overflow_ratio=(f0+delta if f0+delta>1 else 0),mass_error=abs((N*m).sum()+ov[:,:,0].sum()-M*(f0+delta))/(M*(f0+delta)))
def main():
 rows=[edge(B,x,d) for B in (32,48,64,96) for x,d in ((.99,.005),(.99,.015),(.99,0),(.9,.05),(.5,.01))]
 json.dump(rows,open('edge-results.json','w'),indent=2)
 # Generate separately named instrumented source. Preserve original bytes.
 s=pathlib.Path('sectional.py').read_text()
 s=s.replace('vapor_step(N,ov,m,D,f,v,H,dt,ledger,diffusion)\n  w=', '''oldov=ov[:,:,0].copy()
  beforeN=N.copy()
  vapor_step(N,ov,m,D,f,v,H,dt,ledger,diffusion)
  if ov[:,:,0].sum()>oldov.sum() and not any(x['operator']=='vapor' for x in traces):
   traces.append(trace('vapor',t,oldov,ov,beforeN,m))
  w=''')
 s=s.replace('if mode!=3:coag(N,ov,m,D,V,f[\'rho\'],T,md,w,dt,dz,mode,ledger,breakup,ice_breakup)', '''oldov=ov[:,:,0].copy()
  beforeN=N.copy()
  if mode!=3:coag(N,ov,m,D,V,f['rho'],T,md,w,dt,dz,mode,ledger,breakup,ice_breakup)
  if ov[:,:,0].sum()>oldov.sum() and not any(x['operator']=='collision' for x in traces):
   traces.append(trace('collision',t,oldov,ov,beforeN,m))''')
 s=s.replace("f=fixture(n,case);m,D,V=setup(B);N,ov=seed(f,m,D,shape)","traces=[];f=fixture(n,case);m,D,V=setup(B);N,ov=seed(f,m,D,shape)")
 s=s.replace('return row,np.array(out)',"row['trace']=traces\n return row,np.array(out)")
 s+='''\ndef trace(operator,t,oldov,ov,beforeN,m):
 d=ov[:,:,0]-oldov
 ph,k=np.unravel_index(d.argmax(),d.shape)
 return dict(operator=operator,start_s=t,phase=int(ph),cell=int(k),excess_kg=float(d.sum()),cell_excess_kg=float(d[ph,k]),pre_top_number=float(beforeN[ph,k,-1]),pre_top_mass=float(beforeN[ph,k,-1]*m[-1]),pre_occupied_bins=np.flatnonzero(beforeN[ph,k]).tolist())
'''
 pathlib.Path('sectional_traced.py').write_text(s)
 import sectional_traced as tr
 for c in ('cold_snow','warm_nose_snow','dry_snow'):
  row,*_=tr.simulate(c,80,48,2.5,0,True,False,'bounded',True)
  print(c,row['time_s'],row['trace'],flush=True)
  with open('trace-results.jsonl','a') as out:out.write(json.dumps(row)+'\n')
if __name__=='__main__':main()
