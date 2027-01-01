import numpy as np,json
from representative import reduce_three,moments
rng=np.random.default_rng(20270102)
rows=[]
def run_case(name,m,r,dens,n):
 A=np.column_stack((n,n*m,n*r,n*np.divide(r,dens)))
 O,pri,alpha,ok,e=reduce_three(A);a=moments(A);b=moments(O)
 E=np.abs(b-a)/np.maximum(np.abs(a),1e-300)
 # Compare variance via stable centered definition for primary.
 Y=A[:,1:]/A[:,0,None];mu=A[:,1:].sum(0)/A[:,0].sum()
 Z=O[O[:,0]>0];z=Z[:,1:]/Z[:,0,None] if len(Z) else np.empty((0,3))
 if pri<3:
  va=np.sum(A[:,0]*(Y[:,pri]-mu[pri])**2);vb=np.sum(Z[:,0]*(z[:,pri]-mu[pri])**2)
  varerror=abs(vb-va)/max(va,1e-300)
 else:varerror=0.
 valid=bool(ok and np.all(O>=0) and np.all(O[:,2]<=O[:,1]*(1+1e-12)) and np.all(O[:,3]*917>=O[:,2]*(1-1e-12)) and np.all(O[:,3]*100<=O[:,2]*(1+1e-12)))
 rows.append(dict(name=name,primary=int(pri),alpha=float(alpha),valid=valid,extensive_max=float(max(E[:4])),primary_variance_error=float(varerror),six_moment_relative=E[4:].tolist(),input=A.tolist(),output=O.tolist()))
for case in range(1000):
 # one bin; realistic width about 2x mass, rime fractions/density arbitrary.
 scale=10**rng.uniform(-14,-4);m=scale*rng.uniform(.5,1.,3);n=10**rng.uniform(-3,5,3);r=m*rng.uniform(0,1,3);dens=rng.uniform(160,900,3)
 run_case('mixed-'+str(case),m,r,dens,n)
for case in range(100):
 scale=10**rng.uniform(-14,-4);m=scale*rng.uniform(.5,1.,3);n=10**rng.uniform(-3,5,3);run_case('dry-'+str(case),m,np.zeros(3),np.ones(3)*917,n)
for case in range(100):
 scale=10**rng.uniform(-14,-4);m=np.full(3,scale);n=10**rng.uniform(-3,5,3);r=m*rng.uniform(0,1,3);dens=rng.uniform(160,900,3);run_case('equal-mass-'+str(case),m,r,dens,n)
for case in range(100):
 scale=10**rng.uniform(-14,-4);m=np.full(3,scale);n=10**rng.uniform(-3,5,3);r=m*.4;dens=rng.uniform(160,900,3);run_case('equal-mass-rime-'+str(case),m,r,dens,n)
for case in range(100):
 scale=10**rng.uniform(-14,-4);m=scale*rng.uniform(.5,1.,3);n=10**rng.uniform(-18,18,3);r=m*rng.uniform(0,1,3);dens=rng.uniform(160,900,3);run_case('extreme-weight-'+str(case),m,r,dens,n)
json.dump(rows,open('local-controls.json','w'),indent=1)
for pref in ('mixed','dry','equal-mass-','equal-mass-rime','extreme'):
 subset=[r for r in rows if r['name'].startswith(pref)]
 print(pref,len(subset),'invalid',sum(not r['valid'] for r in subset),'limited',sum(r['alpha']<1-1e-10 for r in subset),'max extensive',max(r['extensive_max'] for r in subset),'max var',max(r['primary_variance_error'] for r in subset),flush=True)
print('total',len(rows),'invalid',sum(not r['valid'] for r in rows),'limited',sum(r['alpha']<1-1e-10 for r in rows),flush=True)
