"""Replay identical R12 with per-call first product overflow metadata.
This does not recover sub-bin parent true mass in R12: fixed pivots already
lost it. Reports represented parents and mass/count, not root-cause attribution."""
import pathlib,json,numpy as np
s=pathlib.Path('sectional_traced.py').read_text()
# add optional diagnostics arrays to instrument the actual R12 deposit calls
s=s.replace('forced_fragment=-1.):','forced_fragment=-1.,cross_trace=None):')
s=s.replace('ledger[1]+=deposit(N[phase,k],ov[phase,k],ncol,mm,m)','''if cross_trace is not None and ncol>0 and mm>m[-1]:
       cross_trace[0]+=ncol*mm;cross_trace[1]+=ncol
       if cross_trace[2]==0:
        cross_trace[2:10]=np.array([1.,float(k),float(q),float(r),float(i),float(j),mm,ncol])
      ledger[1]+=deposit(N[phase,k],ov[phase,k],ncol,mm,m)''')
s=s.replace('def growth_apply(N,ov,m,D,phase,mask,delta,ledger):','def growth_apply(N,ov,m,D,phase,mask,delta,ledger,cross_trace=None):')
s=s.replace('ledger[1]+=deposit(N[phase,k],ov[phase,k],xx[j],mm,m)','''if cross_trace is not None and xx[j]>0 and mm>m[-1]:
     cross_trace[0]+=xx[j]*mm;cross_trace[1]+=xx[j]
     if cross_trace[2]==0:cross_trace[2:10]=np.array([1.,float(k),float(phase),float(phase),float(j),-1.,mm,xx[j]])
    ledger[1]+=deposit(N[phase,k],ov[phase,k],xx[j],mm,m)''')
s=s.replace('def vapor_step(N,ov,m,D,f,v,H,dt,ledger,diffusion=True):','def vapor_step(N,ov,m,D,f,v,H,dt,ledger,diffusion=True,cross_trace=None):')
s=s.replace('growth_apply(N,ov,m,D,phase,mask,proposed,ledger)','growth_apply(N,ov,m,D,phase,mask,proposed,ledger,cross_trace)')
s=s.replace('vapor_step(N,ov,m,D,f,v,H,dt,ledger,diffusion)\n  if','ct=np.zeros(10);vapor_step(N,ov,m,D,f,v,H,dt,ledger,diffusion,ct)\n  if')
s=s.replace("trace('vapor',t,oldov,ov,beforeN,m)","dict(trace('vapor',t,oldov,ov,beforeN,m),parents=ct.tolist())")
s=s.replace("if mode!=3:coag(N,ov,m,D,V,f['rho'],T,md,w,dt,dz,mode,ledger,breakup,ice_breakup)","ct=np.zeros(10)\n  if mode!=3:coag(N,ov,m,D,V,f['rho'],T,md,w,dt,dz,mode,ledger,breakup,ice_breakup,cross_trace=ct)")
s=s.replace("trace('collision',t,oldov,ov,beforeN,m)","dict(trace('collision',t,oldov,ov,beforeN,m),parents=ct.tolist())")
pathlib.Path('sectional_parent_trace.py').write_text(s)
if __name__=='__main__':
 import sectional_parent_trace as tr
 for c in ('cold_snow','warm_nose_snow','dry_snow'):
  r,*_=tr.simulate(c,80,48,2.5,0,True,False,'bounded',True)
  print(c,r['time_s'],r['trace'],flush=True)
  with open('parent-trace-results.jsonl','a') as f:f.write(json.dumps(r)+'\n')
