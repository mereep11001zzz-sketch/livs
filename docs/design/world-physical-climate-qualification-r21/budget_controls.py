import json,time,numpy as np
from scipy.integrate import solve_ivp
from collision_budget import budget
rng=np.random.default_rng(20270102)
rows=[]
# Frozen-parent-only benchmark: products deliberately excluded for isolate.
def ref(N,K):
 def rhs(t,y):return -y*(K@y)
 sol=solve_ivp(rhs,[0,1],N,method='Radau',rtol=1e-10,atol=1e-12)
 assert sol.success
 return sol.y[:,-1]
def step(N,K,scheme,steps):
 N=N.copy(); B=len(N);events=raw_total=0.;viol=0.
 old=np.zeros((2,B,4));rates=np.zeros((2,2,B,B));rates[0,0]=K/steps
 for _ in range(steps):
  old[0,:,0]=N;old[0,:,1]=N
  raw=np.zeros_like(rates);raw[0,0]=np.triu(rates[0,0]*N[:,None]*N[None,:]);raw[0,0].flat[::B+1]*=.5
  fin,c,d,v=budget(raw,rates,old,1e100,scheme)
  N-=c[0];events+=fin.sum();raw_total+=raw.sum();viol=max(viol,v)
 return N,events,raw_total,viol
for kind in ['self','equal','trace','multi']:
 for stiffness in [.01,.1,1.,10.,100.]:
  for rep in range(1 if kind!='multi' else 4):
   if kind=='self':N=np.array([1.]);K=np.array([[stiffness]])
   elif kind=='equal':N=np.array([1.,1.]);K=np.array([[0.,stiffness],[stiffness,0.]])
   elif kind=='trace':N=np.array([1.,1e-6]);K=np.array([[0.,stiffness],[stiffness,0.]])
   else:
    N=10**rng.uniform(-3,1,6);K=10**rng.uniform(-1,1,(6,6));K=(K+K.T)*.5;K*=stiffness/max(K@N)
   R=ref(N,K)
   for sc in [1,2,3,5,6]:
    for steps in [1,4,16,64]:
     Z,E,raw,v=step(N,K,sc,steps)
     rows.append(dict(kind=kind,stiffness=stiffness,rep=rep,scheme=sc,steps=steps,initial=N.tolist(),reference=R.tolist(),computed=Z.tolist(),relative_l1=float(np.abs(Z-R).sum()/N.sum()),trace_error=float(np.max(np.abs(Z-R)/N)),ledger_error=float(abs(N.sum()-Z.sum()-2*E)/N.sum()),min_N=float(Z.min()),violation=v,events=E,raw=raw))
# Thermal mixed pair with same count proposal; verify heat and positivity under cross demand.
thermal=[]
for scheme in [1,2,3,5,6]:
 for h in [0.,.1,1.,10.]:
  N=np.array([[2.,1.],[3.,4.]]);old=np.zeros((2,2,4));old[:,:,0]=N;old[:,:,1]=N*np.array([[.2,.6],[.4,.8]])
  rates=np.ones((2,2,2,2))*5;raw=np.zeros_like(rates)
  for q in range(2):
   for r in range(q,2):
    for i in range(2):
     for j in range(i if q==r else 0,2):raw[q,r,i,j]=rates[q,r,i,j]*N[q,i]*N[r,j]*(.5 if q==r and i==j else 1.)
  f,c,d,v=budget(raw,rates,old,h,scheme)
  thermal.append(dict(scheme=scheme,heat=h,heat_used=float(d[1,5]),residual=float(d[1,8]),violation=v,min_N=float((N-c).min()),events=float(f.sum())))
assert all(r['min_N']>=-1e-12 and r['ledger_error']<1e-10 and r['violation']<=1e-12 for r in rows)
assert all(r['min_N']>=-1e-12 and r['residual']<1e-12 and r['violation']<=1e-12 for r in thermal)
json.dump(dict(rows=rows,thermal=thermal),open('budget-results.json','w'),indent=2)
print('controls',len(rows),len(thermal))
for sc in [1,2,3,5,6]:
 a=[r for r in rows if r['scheme']==sc and r['steps']==4]
 print(sc,'median',np.median([r['relative_l1'] for r in a]),'max',max(r['relative_l1'] for r in a),'trace max',max(r['trace_error'] for r in a))
