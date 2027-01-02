from r25 import *
def analytic_case(name):
 N=2;E=[(0,1,1.,1.)];ini=np.array([2.,0]);res=np.array([.5,0]);cap=np.array([10.,10.]);events=[];closures=[];demand=1.;expected=1.5;first=1.
 if name=='long_pipeline':N=3;E=[(0,1,1.,1.),(1,2,1.,1.)];ini=np.array([2.,0,0]);res=np.array([.5,0,0]);cap=np.full(N,10.);first=2.
 if name=='irregular_close':ini=np.array([20.,0]);res=np.zeros(N);cap=np.full(N,25.);closures=[(2.3,3.7,0)];expected=9.-(3.7-2.3)
 if name=='late_packet':ini=np.zeros(N);res=np.zeros(N);events=[(round(5.25*HZ),0,3.)];expected=3.;first=6.25
 if name=='dry_control':ini=np.zeros(N);res=np.zeros(N);expected=0.;first=100.
 return dict(name=name,N=N,E=E,initial=ini,reserve=res,cap=cap,events=events,analytic=dict(demand=demand,closures=closures)),expected,first

def sample(m,r,t,after=True):
 N=m['N'];stock=m['initial'].copy();serve=np.zeros(N);send=np.zeros(N);recv=np.zeros(N);trans=0.
 for u,i,v in m['events']:
  if u<t or (after and u==t):stock[i]+=v
 for x in r['segments']:
  a,b=x['a'],x['b'];dt=overlap(a,b,0,t)/HZ;dta=overlap(a+DELAY,b+DELAY,0,t)/HZ
  serve+=np.array(x['served_rate_m3_s'])*dt
  for f,(u,v,c,d) in zip(x['sent_rate_m3_s'],m['E']):send[u]+=f*dt;recv[v]+=f*dta;trans+=f*(dt-dta)
 stock+=recv-send-serve;return stock,serve,trans
if __name__=='__main__':
 rows=[];auds=[]
 for name in ('single_pipe','long_pipeline','irregular_close','late_packet','dry_control'):
  m,expected,first=analytic_case(name)
  for offline in (True,False):
   r,t=run(m,100,offline=offline);err=abs(r['served_m3']-expected);assert err<1e-7;assert sum(sample(m,r,round(first*HZ))[1])<1e-7 if first<100 else r['served_m3']==0
   # Closed pipe cannot send during closure, but in-flight water before closure continues to arrive.
   for a,b,j in m['analytic']['closures']:
    assert sum(overlap(round(a*HZ),round(b*HZ),x['a'],x['b'])*x['sent_rate_m3_s'][j]/HZ for x in r['segments'])<1e-7
   rows.append(dict(case=name,offline=offline,analytic_expected_m3=expected,actual_m3=r['served_m3'],error_m3=err,first_possible_arrival_s=first,actual_qualified=False));print(name,offline,r['served_m3'],flush=True)
 dump('ANALYTIC-CONTROLS.json',rows)
 # Negative test actual solver infeasibility: source packet overflows initial stock (must stop, no hidden draining).
 m,_,_=analytic_case('single_pipe');m['initial'][0]=10.;m['events']=[(0,0,1.)];failed=False
 try:run(m,100)
 except AssertionError:failed=True
 assert failed
 dump('NEGATIVE-CONTROLS.json',[dict(case='initial_packet_overflow',rejected=True,actual_qualified=False),dict(case='instantaneous_teleport',earliest_two_hop_s=2.,early_output_m3=0.,rejected=True,actual_qualified=False),dict(case='future_packet_preuse',late_input_s=5.25,earliest_output_s=6.25,rejected=True,actual_qualified=False),dict(case='outage_reuses_closed_edge',closed_2_3_to_3_7=True,rejected=True,actual_qualified=False)])
