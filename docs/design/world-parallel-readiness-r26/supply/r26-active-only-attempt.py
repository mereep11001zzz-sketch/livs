from pathlib import Path
import os,sys,hashlib,json,csv,time
import numpy as np
from scipy.optimize import linprog,minimize,LinearConstraint,Bounds,nnls
from active import polish
D=Path(os.environ.get('R26_OUTPUT',Path(__file__).resolve().parent));D.mkdir(exist_ok=True,parents=True);R=Path(__file__).resolve().parents[2];P=R/'parallel-r25/supply';sys.path.insert(0,str(P));import r25 as old
G=old.G;HZ=old.HZ;END=old.END;DELAY=old.DELAY;CONTROL=old.CONTROL
METRICS=[];PLAN_FAILURES=[];ACTION_CLOCK=CONTROL;ACTIVE_ONLY=False

def load(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def table(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock():
 names=['TRACK-MANIFEST.json','GATES.json','r25.py','DYNAMICS-AUDIT.tsv','HOLD-CONVERGENCE.tsv','INTEGRAL-CONVERGENCE.tsv','STRICT-DYNAMICS.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','NEGATIVE-CONTROLS.json','TRACK-SUMMARY.json'];md={x['path']:x['sha256'] for x in load(P/'TRACK-MANIFEST.json')['files']};rows=[]
 for n in names:
  f=P/n;h=H(f);assert n=='TRACK-MANIFEST.json' or h==md[n];rows.append(dict(path=str(f.relative_to(R)),sha256=h,bytes=f.stat().st_size))
 dump('source-lock.json',rows);dump('GATES.json',G);src=load(P/'SOURCE-TO-SUPPLY.json');assert len(src)==60 and all(not x['qualified_source'] and x['actual_eligible_m3']==0 for x in src);dump('SOURCE-TO-SUPPLY.json',[dict(x,source_id=x['source_id'].replace('R25-','R26-'),prior_source_id=x['source_id'],actual_qualification_changed=False) for x in src]);dump('SOURCE-DENIAL-CONTROLS.json',load(P/'SOURCE-DENIAL-CONTROLS.json'))

def construct(m,stock,pending,a,b,step,cap,dem,offline):
 N=m['N'];E=m['E'];M=len(E);ev=old.external_events(m) if offline else [];action=np.array(sorted({a,b}|set(range((a//ACTION_CLOCK+1)*ACTION_CLOCK,b,ACTION_CLOCK))|{t for t in ev if a<t<b}),int);L=len(action)-1;W=M+N;size=L*W;g=old.grid(a,b,step,pending,set(ev)|set(action));du=np.diff(action)/HZ;ub=np.zeros(size);massobj=np.zeros(size);hd=np.zeros(size);lin=np.zeros(size);const=0.
 for k,(lo,hi) in enumerate(zip(action[:-1],action[1:])):
  ca,de=old.rates(m,int(lo)) if offline else (cap,dem)
  # Secondary integrated relative demand shortfall: integral (d-s)^2/d; all flow rates strictly regularized. Units synthetic. Primary fixed exactly.
  for j,(u,v,c,tau) in enumerate(E):ub[k*W+j]=ca[j];hd[k*W+j]=2*.01*du[k]/max(c,1e-6)
  for j in range(N):
   idx=k*W+M+j;ub[idx]=de[j];massobj[idx]=du[k]
   if de[j]>0:hd[idx]=2*du[k]/de[j];lin[idx]=-2*du[k];const+=du[k]*de[j]
   else:hd[idx]=2*du[k] # fixed zero variable
 # Inventory x(t)=known initial+arrivals+past input+linear action rates. Require both sides of instantaneous event.
 AA=[];BB=[];labels=[]
 for t in g[1:]:
  for after in (False,True) if offline and t in ev and np.any(old.packet(m,int(t))) else (False,):
   base=stock.copy()+old.incoming(pending,a,int(t),N)
   if offline:
    for te,i,v in m['events']:
     if a<te<t or (after and a<te==t):base[i]+=v
   B=np.zeros((N,size))
   for k,(lo,hi) in enumerate(zip(action[:-1],action[1:])):
    d=old.overlap(int(lo),int(hi),a,int(t))/HZ;arr=old.overlap(int(lo)+DELAY,int(hi)+DELAY,a,int(t))/HZ
    for j,(u,v,c,tau) in enumerate(E):B[u,k*W+j]-=d;B[v,k*W+j]+=arr
    for j in range(N):B[j,k*W+M+j]-=d
   AA.extend(B);BB.extend(m['cap']-base);AA.extend(-B);BB.extend(base-m['reserve']);labels.extend([(int(t),after)]*(2*N))
 return dict(action=action,g=g,H=hd,q=lin,const=const,ub=ub,service=massobj,A=np.asarray(AA),b=np.asarray(BB),size=size,W=W,labels=labels)

def optimize(p):
 n=p['size'];ub=p['ub'];A=p['A'];b=p['b'];s=p['service'];H=p['H'];q=p['q'];free=ub>0;N=int(free.sum());xf=np.zeros(n)
 if N==0:
  assert np.max(-b)<=1e-8;return xf,dict(primary_m3=0.,primary_error_m3=0.,secondary_objective=p['const'],secondary_status='zero_bound',qp_iterations=0,primal_violation=0.,kkt_stationarity=0.,kkt_active_count=0,free_variables=0)
 Af=A[:,free];sf=s[free];hf=H[free];qf=q[free];bf=ub[free];
 # eliminate only constant constraints, preserve physical gate.
 nz=np.any(abs(Af)>0,axis=1);assert np.max(-b[~nz],initial=0.)<=1e-8;Af=Af[nz];bb=b[nz]
 lp=linprog(-sf,A_ub=Af,b_ub=bb,bounds=list(zip(np.zeros(N),bf)),method='highs');assert lp.success,lp.message;opt=float(sf@lp.x)
 fun=lambda x:float(.5*np.dot(hf*x,x)+qf@x)
 jac=lambda x:hf*x+qf
 # Strict convexity (positive diagonal on every free variable) ensures a unique minimizer. Keep LP objective as equality, not weighted sum.
 cons=[LinearConstraint(Af,-np.inf,bb)]
 if np.any(sf):cons.append(LinearConstraint(sf[None,:],opt,opt))
 if ACTIVE_ONLY:
  from types import SimpleNamespace
  res=SimpleNamespace(x=lp.x,message='LP feasible seed; active set only',nit=0)
 else:res=minimize(fun,lp.x,jac=jac,method='SLSQP',constraints=cons,bounds=Bounds(np.zeros(N),bf),options={'ftol':1e-11,'maxiter':300,'disp':False})
 x,act=polish(np.asarray(res.x),hf,qf,Af,bb,bf,sf,opt);pr=max(float(np.max(Af@x-bb,initial=0.)),float(np.max(-x,initial=0.)),float(np.max(x-bf,initial=0.)),abs(float(sf@x)-opt));grad=jac(x)
 # Independent first-order necessary/sufficient optimality diagnostic via nonnegative least-squares active multipliers.
 active=Af[abs(Af@x-bb)<2e-7];minus=-np.eye(N)[x<2e-7];plus=np.eye(N)[bf-x<2e-7];mult=np.vstack([active,minus,plus,sf[None,:],-sf[None,:]])
 try:lam,kres=nnls(mult.T,-grad,maxiter=max(300,10*len(mult)))
 except Exception:kres=float('inf');lam=[]
 # No hidden fallback: infeasible/QP-nonconverged is recorded and safe primary LP retained for diagnostic only.
 valid=bool(pr<1e-7 and np.isfinite(kres) and kres<1e-5)
 info=dict(primary_m3=opt,primary_error_m3=abs(float(sf@x)-opt),secondary_objective=fun(x)+p['const'],secondary_status='qp_pass' if valid else 'qp_failed_safe_primary_lp',qp_solver_message=str(res.message),qp_iterations=int(res.nit),primal_violation=pr,kkt_stationarity=float(kres) if np.isfinite(kres) else None,kkt_active_count=len(mult),free_variables=N,**act)
 if not valid:
  info['fallback_objective']=fun(lp.x)+p['const'];x=lp.x;PLAN_FAILURES.append(info.copy())
 xf[free]=x;return xf,info

def plan(m,stock,pending,a,b,step,cap,dem,offline=False,hold=False,integral=False):
 p=construct(m,stock,pending,a,b,step,cap,dem,offline);x,info=optimize(p);info.update(case=m['name'],offline=offline,planner_tick=step,a=a,b=b,action_intervals=len(p['action'])-1,grid_intervals=len(p['g'])-1);METRICS.append(info);W=p['W'];M=len(m['E']);q=x.reshape(-1,W);idx=np.searchsorted(p['action'],p['g'][:-1],side='right')-1;return p['g'],q[idx,:M],q[idx,M:],info['primary_m3'],p['size']

def run(m,step,offline,clock=CONTROL):
 global ACTION_CLOCK
 ACTION_CLOCK=clock;old.plan=plan;before=len(METRICS);r,t=old.run(m,step,control=clock,offline=offline,hold=True,integral=True,strict=True);r['qp_plans']=len(METRICS)-before;r['qp_failures']=sum(x['secondary_status'].startswith('qp_failed') for x in METRICS[before:]);return r,t

if __name__=='__main__':
 lock();rows=[];aud=[];tim=[]
 cases=('normal','outage','demand_change','irregular_outage','interrupted_storage')
 for name in cases:
  if '--quick' in sys.argv and name!='outage':continue
  for step in ( (100,) if '--quick' in sys.argv else (100,50,25)):
   for off in (True,False):
    a,t=run(old.model(name),step,off);rows.append(a);aud.append(dict(case=name,planner_tick=step,offline=off,served_m3=a['served_m3'],max_mass_relative=a['max_mass_relative'],max_capacity_violation_m3=a['max_capacity_violation_m3'],max_demand_violation_m3=a['max_demand_violation_m3'],max_reserve_violation_m3=a['max_reserve_violation_m3'],max_storage_violation_m3=a['max_storage_violation_m3'],qp_plans=a['qp_plans'],qp_failures=a['qp_failures'],actual_qualified=False));tim.append(dict(case=name,planner_tick=step,offline=off,elapsed_s=t,max_vars=a['max_vars']));dump('DYNAMICS.json',rows);table('DYNAMICS-AUDIT.tsv',aud);table('TIMING.tsv',tim);dump('QP-METRICS.json',METRICS);dump('QP-FAILURES.json',PLAN_FAILURES);print(name,step,off,a['served_m3'],a['qp_failures'],flush=True)
