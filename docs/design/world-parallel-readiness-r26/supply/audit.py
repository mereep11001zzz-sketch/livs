from r26 import *
from collections import Counter
# Independent reconstruction of stored/in-transit/service via overlap of all historical departures; no queue mutation.
def sample(m,r,t,after=True):
 N=m['N'];stock=m['initial'].copy();serve=np.zeros(N);send=np.zeros(N);recv=np.zeros(N);trans=0.
 for u,i,v in m['events']:
  if u<t or (after and u==t):stock[i]+=v
 for x in r['segments']:
  a,b=x['a'],x['b'];dt=old.overlap(a,b,0,t)/HZ;dta=old.overlap(a+DELAY,b+DELAY,0,t)/HZ;serve+=np.array(x['served_rate_m3_s'])*dt
  for f,(u,v,c,d) in zip(x['sent_rate_m3_s'],m['E']):send[u]+=f*dt;recv[v]+=f*dta;trans+=f*(dt-dta)
 stock+=recv-send-serve;return stock,serve,trans

def compare(a,b,m):
 x=np.asarray([np.r_[*sample(m,a,t)] for t in range(0,END+1,100)]);y=np.asarray([np.r_[*sample(m,b,t)] for t in range(0,END+1,100)]);N=m['N'];err=float(abs(x[:,N:2*N]-y[:,N:2*N]).sum(axis=1).max());full=float(abs(x-y).sum(axis=1).max()/max(1.,a['supplied_m3']));return dict(checkpoint_service_L1_m3=err,checkpoint_full_relative_L1=full,final_total_service_diff_m3=abs(a['served_m3']-b['served_m3']),service_pass=err<=G['matched_service_checkpoint_abs_m3_max'],full_pass=err<=G['matched_service_checkpoint_abs_m3_max'] and full<=G['matched_checkpoint_L1_relative_max'])
def fairness_metric(m,r):
 N=m['N'];demand=np.zeros(N);served=np.zeros(N);deficit=0.
 for x in r['segments']:
  dt=(x['b']-x['a'])/HZ;_,d=old.rates(m,x['a']);s=np.array(x['served_rate_m3_s']);demand+=d*dt;served+=s*dt;mask=d>0;deficit+=float(np.sum((d[mask]-s[mask])**2/d[mask])*dt)
 return dict(relative_deficit_integral=deficit,service_rates=[float(s/d) if d>0 else None for d,s in zip(demand,served)],total_served=float(served.sum()))
if __name__=='__main__':
 rows=load(D/'DYNAMICS.json');cp=[];ep=[];fair=[]
 for r in rows:
  m=old.model(r['case']);error=0.;arerr=0.;
  for seg in r['segments']:
   a,b=seg['a'],seg['b'];s,v,tr=sample(m,r,b,after=False);error=max(error,float(abs(s-np.array(seg['stock1'])).sum()),float(abs(v-np.array(seg['delivered_total_m3'])).sum()),abs(tr-seg['transit_m3']));ar=np.zeros(m['N'])
   for x in r['segments']:
    da=old.overlap(a,b,x['a']+DELAY,x['b']+DELAY)/HZ
    for f,(u,j,c,tau) in zip(x['sent_rate_m3_s'],m['E']):ar[j]+=f*da
   arerr=max(arerr,float(abs(ar-np.array(seg['arrival_m3'])).sum()))
  assert error<1e-7 and arerr<1e-7;ep.append(dict(case=r['case'],offline=r['offline'],planner_tick=r['planner_tick'],endpoint_error_m3=error,arrival_error_m3=arerr,strict_repair_m3=r['strict_repair_m3'],actual_qualified=False));fair.append(dict(case=r['case'],offline=r['offline'],planner_tick=r['planner_tick'],**fairness_metric(m,r),actual_qualified=False))
 for case in sorted({x['case'] for x in rows}):
  m=old.model(case)
  for off in (True,False):
   q=sorted([x for x in rows if x['case']==case and x['offline']==off],key=lambda x:-x['planner_tick'])
   for a,b in zip(q[:-1],q[1:]):cp.append(dict(case=case,offline=off,coarse_plan_tick=a['planner_tick'],fine_plan_tick=b['planner_tick'],**compare(a,b,m),actual_qualified=False))
 table('CONVERGENCE.tsv',cp);table('ENDPOINT-AUDIT.tsv',ep);dump('FAIRNESS-METRICS.json',fair)
 # Same R25 trajectory detailed evidence (two representative irregular cases) vs R26 at same plan resolution. No claim of policy dominance.
 oldrows=load(P/'INTEGRAL-SELECTED-DYNAMICS.json');match=[]
 for r in oldrows:
  m=old.model(r['case']);q=next(x for x in rows if (x['case'],x['offline'],x['planner_tick'])==(r['case'],r['offline'],r['planner_tick']));match.append(dict(case=r['case'],offline=r['offline'],planner_tick=r['planner_tick'],R25=fairness_metric(m,r),R26=fairness_metric(m,q),actual_qualified=False))
 dump('MATCHED-FAIRNESS-COMPARISON.json',match);print(len(cp),sum(x['full_pass'] for x in cp),len(ep),len(match),flush=True)
