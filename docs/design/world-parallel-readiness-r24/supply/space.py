from r24 import *
from statistics import median
# Independent spatial subdivision of a pipe into equal parallel subpipes; same capacity and delay. Exact network-flow equivalence of aggregate feasible flows.
def solve(m,dt,split=1,copies=1):
 N=m['N'];M=len(m['E']);Hh=int(T/dt);E=[]
 for k in range(copies):
  for u,v,c,t in m['E']:
   E.extend([(u+k*N,v+k*N,c/split,t)]*split)
 mm=dict(N=N*copies,E=E,initial=np.tile(m['initial'],copies),reserve=np.tile(m['reserve'],copies),cap=np.tile(m['cap'],copies));caps=[];dem=[];inp=[]
 for j in range(Hh):
  a,b=rates(m,j*dt);caps.append(np.tile(np.repeat(a/split,split),copies));dem.append(np.tile(b,copies));inp.append(np.tile(packet(m,j*dt),copies))
 st=time.perf_counter();f,s,c,o,stat=lp(mm,mm['initial'],np.zeros((Hh,N*copies)),np.array(caps),np.array(dem),np.array(inp),dt,'space');elapsed=time.perf_counter()-st;return dict(served_m3=float(c.sum()),service_by_copy_m3=c.reshape(Hh,copies,N).sum(axis=(0,2)).tolist(),max_predeparture_storage_m3=float(s.max()),vars=stat['vars'],iterations=stat['iterations'],actual_qualified=False),elapsed
if __name__=='__main__':
 rows=[];time_rows=[];cases=['normal','outage','demand_change','all_cut','dry','late','r23_handoff'];
 for name in cases:
  m=model(name);base,_=solve(m,.5,1,1)
  for k in (2,4):
   q,t=solve(m,.5,k,1);e=abs(q['served_m3']-base['served_m3']);assert e<1e-7;rows.append(dict(case=name,segments=k,base_served_m3=base['served_m3'],subdivided_served_m3=q['served_m3'],absolute_error_m3=e,vars=q['vars'],actual_qualified=False))
 table('SPACE-SUBDIVISION.tsv',rows)
 # Repeated CPU benchmark on independent identical district copies: no shared rights, no cross-district invented flow.
 m=model('outage');base,_=solve(m,.5,1,1)
 for copies in (1,4,8,16):
  timings=[];sol=[]
  for _ in range(3):q,t=solve(m,.5,1,copies);timings.append(t);sol.append(q);assert max(abs(v-base['served_m3']) for v in q['service_by_copy_m3'])<1e-7
  assert all(q['served_m3']==sol[0]['served_m3'] for q in sol);time_rows.append(dict(districts=copies,nodes=5*copies,edges=8*copies,vars=sol[0]['vars'],served_m3=sol[0]['served_m3'],expected_served_m3=base['served_m3']*copies,max_copy_error_m3=max(abs(v-base['served_m3']) for v in sol[0]['service_by_copy_m3']),timing_s=timings,median_s=median(timings),actual_qualified=False));dump('SCALE-BENCH.json',time_rows);print(copies,sol[0]['vars'],median(timings),flush=True)
