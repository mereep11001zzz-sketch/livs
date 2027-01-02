from controls import *

def sequential(m,r,grid):
 N=m['N'];stock=m['initial'].copy()+packet(m,0);served=np.zeros(N);trans=0.;maxmass=0.;out=[np.r_[stock,served,trans]];tot=float(stock.sum())
 for a,b in zip(grid[:-1],grid[1:]):
  for x in r['segments']:
   d=overlap(a,b,x['a'],x['b'])/HZ;da=overlap(a,b,x['a']+DELAY,x['b']+DELAY)/HZ;sv=np.array(x['served_rate_m3_s'])*d;stock-=sv;served+=sv
   for f,(u,v,c,tau) in zip(x['sent_rate_m3_s'],m['E']):stock[u]-=f*d;stock[v]+=f*da;trans+=f*(d-da)
  for t,i,v in m['events']:
   if a<t<=b:stock[i]+=v;tot+=v
  maxmass=max(maxmass,abs(stock.sum()+served.sum()+trans-tot)/max(1.,tot));out.append(np.r_[stock,served,trans])
 return np.array(out),maxmass
if __name__=='__main__':
 rows=load(D/'DYNAMICS.json');sample_audit=[];endpoint_audit=[];conv=[];event=[]
 for r in rows:
  m=model(r['case']);err=0.;arrerr=0.;minres=0.;maxstore=0.;N=m['N'];
  for seg in r['segments']:
   a,b=seg['a'],seg['b'];s,v,tr=sample(m,r,b,after=False);err=max(err,float(abs(s-np.array(seg['stock1'])).sum()),float(abs(v-np.array(seg['delivered_total_m3'])).sum()),abs(tr-seg['transit_m3']));
   # Independently integrate delayed sends from all segments; no queue mutation.
   ar=np.zeros(N)
   for x in r['segments']:
    da=overlap(a,b,x['a']+DELAY,x['b']+DELAY)/HZ
    for f,(u,j,c,tau) in zip(x['sent_rate_m3_s'],m['E']):ar[j]+=f*da
   arrerr=max(arrerr,float(abs(ar-np.array(seg['arrival_m3'])).sum()));minres=max(minres,float(np.max(m['reserve']-s)),0.);maxstore=max(maxstore,float(np.max(s-m['cap'])),0.)
  assert err<1e-7 and arrerr<1e-7;endpoint_audit.append(dict(case=r['case'],planner_tick=r['planner_tick'],offline=r['offline'],segments=len(r['segments']),independent_endpoint_error_m3=err,independent_arrival_error_m3=arrerr,max_reserve_violation_m3=minres,max_storage_violation_m3=maxstore,actual_qualified=False))
  z=[]
  for sample_tick in (100,50,25):
   g=np.arange(0,END+1,sample_tick);s,mass=sequential(m,r,g);target=np.array([np.r_[*sample(m,r,int(t))] for t in g]);e=float(abs(s-target).sum(axis=1).max());assert e<1e-7 and mass<G['mass_relative_max'];z.append((sample_tick,s));sample_audit.append(dict(case=r['case'],planner_tick=r['planner_tick'],offline=r['offline'],sample_tick=sample_tick,independent_sequential_error_m3=e,mass_relative=mass,actual_qualified=False))
  assert np.max(abs(z[0][1]-z[1][1][::2]))<1e-7 and np.max(abs(z[0][1]-z[2][1][::4]))<1e-7
  if r['case'] in ('irregular_outage','interrupted_storage') and not r['offline']:
   close=(round(3.3*HZ),round(7.15*HZ));blocked=[1] if r['case']=='irregular_outage' else [0,2];bad=sum(overlap(*close,x['a'],x['b'])*x['sent_rate_m3_s'][j]/HZ for x in r['segments'] for j in blocked);assert bad<1e-8;event.append(dict(case=r['case'],planner_tick=r['planner_tick'],closed_sent_m3=bad,transit_at_stop_m3=sample(m,r,close[0])[2],transit_at_reopen_m3=sample(m,r,close[1])[2],max_stock_m3=max(sum(x['stock1']) for x in r['segments']),actual_qualified=False))
 for name in sorted(set(x['case'] for x in rows)):
  m=model(name)
  for off in (True,False):
   q=sorted([x for x in rows if x['case']==name and x['offline']==off],key=lambda x:-x['planner_tick']);
   for a,b in zip(q[:-1],q[1:]):
    x=np.array([np.r_[*sample(m,a,int(t))] for t in range(0,END+1,100)]);y=np.array([np.r_[*sample(m,b,int(t))] for t in range(0,END+1,100)]);N=m['N'];err=float(abs(x[:,N:2*N]-y[:,N:2*N]).sum(axis=1).max());full=float(abs(x-y).sum(axis=1).max()/max(1.,a['supplied_m3']));ok=err<=G['matched_service_checkpoint_abs_m3_max'] and full<=G['matched_checkpoint_L1_relative_max'];conv.append(dict(case=name,offline=off,coarse_plan_tick=a['planner_tick'],fine_plan_tick=b['planner_tick'],checkpoint_service_L1_m3=err,checkpoint_full_relative_L1=full,final_total_service_diff_m3=abs(a['served_m3']-b['served_m3']),service_pass=err<=G['matched_service_checkpoint_abs_m3_max'],full_pass=ok,actual_qualified=False))
 table('INDEPENDENT-ENDPOINT-AUDIT.tsv',endpoint_audit);table('SAMPLING-AUDIT.tsv',sample_audit);table('PLANNER-CONVERGENCE.tsv',conv);dump('INTERRUPTION-AUDIT.json',event);print(len(endpoint_audit),len(sample_audit),len(conv),len(event))
