from pathlib import Path
import os,sys,json,csv,hashlib,time
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix,csr_matrix
D=Path(os.environ.get('R25_OUTPUT',Path(__file__).resolve().parent));D.mkdir(parents=True,exist_ok=True);R=Path(__file__).resolve().parents[2];P=R/'parallel-r24/supply';sys.path.insert(0,str(P));import r24 as old
G=old.G;HZ=200;END=10*HZ;DELAY=HZ;CONTROL=HZ//2

def load(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def table(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock():
 names=['TRACK-MANIFEST.json','GATES.json','MODELS.json','r24.py','TIME-CONVERGENCE.tsv','TRACK-SUMMARY.json','INDEPENDENT-ENUMERATION.json','NEGATIVE-CONTROLS.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','ROUTE-CHANGE.json'];md={x['path']:x['sha256'] for x in load(P/'TRACK-MANIFEST.json')['files']};rows=[]
 for n in names:
  f=P/n;h=H(f);assert n=='TRACK-MANIFEST.json' or h==md[n];rows.append(dict(path=str(f.relative_to(R)),sha256=h,bytes=f.stat().st_size))
 dump('source-lock.json',rows);dump('GATES.json',G);src=load(P/'SOURCE-TO-SUPPLY.json');assert len(src)==60 and all(not x['qualified_source'] and x['actual_eligible_m3']==0 for x in src);dump('SOURCE-TO-SUPPLY.json',[dict(x,source_id=x['source_id'].replace('R24-','R25-'),prior_source_id=x['source_id'],actual_qualification_changed=False) for x in src]);dump('SOURCE-DENIAL-CONTROLS.json',load(P/'SOURCE-DENIAL-CONTROLS.json'))

def model(name):
 if name in ('irregular_outage','irregular_demand','interrupted_storage'):
  m=old.model('outage' if name!='irregular_demand' else 'demand_change');m['name']=name
  if name=='interrupted_storage':m['events']=[(4.15,0,1.),(7.05,0,.5)]
 else:m=old.model(name)
 m['events']=[(round(t*HZ),i,v) for t,i,v in m['events']];return m

def rates(m,t):
 n=m['name'];t=t/HZ
 if 'analytic' in m:
  ca=np.array([e[2] for e in m['E']],float);de=np.zeros(m['N']);de[-1]=m['analytic']['demand'];
  for a,b,j in m['analytic']['closures']:
   if a<=t<b:ca[j]=0.
  return ca,de
 if n.startswith('irregular') or n=='interrupted_storage':
  cap=np.array([e[2] for e in m['E']],float);dem=np.zeros(m['N']);dem[-2:]=[.7,.4]
  if n=='irregular_outage' and 3.3<=t<7.15:cap[1]=0.
  if n=='irregular_demand' and t>=4.15:dem[-2:]=[.25,.85];cap[4]=.2
  if n=='interrupted_storage':
   if 3.3<=t<7.15:cap[[0,2]]=0.
   if 5.2<=t<8.1:cap[[1,3,4,5]]=0.
  return cap,dem
 return old.rates(m,t)

def external_events(m):
 n=m['name'];e={t for t,i,v in m['events']};
 if 'analytic' in m:e.update(round(t*HZ) for a,b,j in m['analytic']['closures'] for t in (a,b));return sorted(e)
 mapping={'outage':[3,7],'demand_change':[4],'all_cut':[3],'late':[5],'r23_handoff':[3,7],'irregular_outage':[3.3,7.15],'irregular_demand':[4.15],'interrupted_storage':[3.3,7.15,5.2,8.1]};e.update(round(t*HZ) for t in mapping.get(n,[]));return sorted(e)
def packet(m,t):
 p=np.zeros(m['N']);
 for tt,i,v in m['events']:
  if tt==t:p[i]+=v
 return p

def grid(a,b,step,pending,extra=()):
 # Close boundaries under physical delay within horizon; piecewise-constant arrival and departure rates on every interval.
 s={a,b}|set(range(a,b,step))|{int(t) for t in extra if a<t<b}
 for x in pending:
  for t in x[:2]:
   if a<t<b:s.add(int(t))
 q=list(s)
 while q:
  t=q.pop()
  for u in (t-DELAY,t+DELAY):
   if a<u<b and u not in s:s.add(u);q.append(u)
 return np.array(sorted(s),int)

def overlap(a,b,c,d):return max(0,min(b,d)-max(a,c))
def incoming(pending,a,b,N):
 q=np.zeros(N)
 for lo,hi,i,r in pending:q[i]+=overlap(a,b,lo,hi)*r/HZ
 return q

def plan(m,stock,pending,a,b,step,cap,dem,offline=False,hold=False,integral=False):
 N=m['N'];E=m['E'];M=len(E);ev=external_events(m) if offline else [];action_bound=set(range((a//CONTROL+1)*CONTROL,b,CONTROL))|{a,b}|set(ev);g=grid(a,b,step,pending,set(ev)|action_bound if hold else ev);Hh=len(g)-1;W=M+2*N;size=Hh*W;obj=np.zeros(size);bnd=[];rows=[];cols=[];vals=[];rhs=[];I=[];J=[];V=[];U=[];service=np.zeros(size);width=np.diff(g)/HZ
 for k,(lo,hi) in enumerate(zip(g[:-1],g[1:])):
  ca,de=rates(m,int(lo)) if offline else (cap,dem);inp=packet(m,int(lo)) if offline and lo>a else np.zeros(N);ar=incoming(pending,int(lo),int(hi),N);dt=width[k]
  for e in range(M):bnd.append((0,float(ca[e]*dt)));obj[k*W+e]=.01*(1+.01*e)+(1e-6*(lo+hi-2*a)/(2*HZ) if integral else 0.)
  for i in range(N):bnd.append((float(m['reserve'][i]),float(m['cap'][i])));obj[k*W+M+i]=.00001*(.5*(dt+(width[k+1] if k+1<Hh else 0.)) if integral else dt)
  for i in range(N):bnd.append((0,float(de[i]*dt)));service[k*W+M+N+i]=1.;obj[k*W+M+N+i]=.001*((lo+hi)/2-a if integral else lo-a)/HZ
  for i in range(N):
   q=k*N+i;rows.extend([q,q]);cols.extend([k*W+M+i,k*W+M+N+i]);vals.extend([1.,1.]);rhs.append(float((stock[i] if k==0 else 0.)+inp[i]+ar[i]));
   if k>0:rows.append(q);cols.append((k-1)*W+M+i);vals.append(-1.);I.append(q);J.append((k-1)*W+M+i);V.append(1.);U.append(float(m['cap'][i]-inp[i]))
   else:I.append(q);J.append(k*W+M+i);V.append(0.);U.append(float(m['cap'][i]-stock[i])) # current packet already checked
   for j,(u,v,cc,tau) in enumerate(E):
    if u==i:rows.append(q);cols.append(k*W+j);vals.append(1.)
    if v==i:
     for p in range(k):
      ov=overlap(int(lo),int(hi),int(g[p])+DELAY,int(g[p+1])+DELAY)
      if ov:rows.append(q);cols.append(p*W+j);vals.append(-ov/(g[p+1]-g[p]))
 n_eq=Hh*N
 if hold:
  for k in range(1,Hh):
   if g[k] in action_bound:continue
   for i in list(range(M))+list(range(M+N,M+2*N)):
    rows.extend([n_eq,n_eq]);cols.extend([k*W+i,(k-1)*W+i]);vals.extend([1./width[k],-1./width[k-1]]);rhs.append(0.);n_eq+=1
 A=coo_matrix((vals,(rows,cols)),shape=(n_eq,size)).tocsr();B=coo_matrix((V,(I,J)),shape=(Hh*N,size)).tocsr();rhs=np.asarray(rhs);U=np.asarray(U);s=linprog(-service,A_eq=A,b_eq=rhs,A_ub=B,b_ub=U,bounds=bnd,method='highs');assert s.success,s.message;opt=float(service@s.x)
 # Strict primary optimal service, then deterministic route/holding/earlier-delivery cost. No future source in online forecast.
 from scipy.sparse import vstack
 B2=vstack([B,csr_matrix(-service[None,:])]);U2=np.r_[U,-opt+1e-10];s2=linprog(obj,A_eq=A,b_eq=rhs,A_ub=B2,b_ub=U2,bounds=bnd,method='highs');assert s2.success,s2.message;assert abs(float(service@s2.x)-opt)<1e-7
 q=s2.x.reshape(Hh,W);return g,q[:,:M]/width[:,None],q[:,M+N:]/width[:,None],opt,size

def run(m,plan_step=CONTROL,control=CONTROL,offline=False,hold=False,integral=False,strict=False):
 N=m['N'];E=m['E'];stock=m['initial'].copy();pending=[];total=float(stock.sum());delivered=np.zeros(N);segments=[];maxmass=maxcap=maxdem=maxreserve=maxstock=0.;t=0;events=set(external_events(m));ev=sorted(events|set(range(0,END+1,control))|{0,END});decisions=0;maxvars=0;packet_log=[];repair=0.;ts=time.perf_counter()
 # Replan only on explicit observations or decision-clock ticks, not display sampling ticks. Future events used solely to stop execution, not supplied to online planner.
 if offline:ev=[0,END]
 for start,stop in zip(ev[:-1],ev[1:]):
  assert t==start;add=packet(m,t);stock+=add;total+=float(add.sum());maxstock=max(maxstock,float(np.max(stock-m['cap'])),0.);assert maxstock<1e-7;packet_log.append(dict(t=t,amount_m3=add.tolist()))
  ca,de=rates(m,t);horizon=END if offline else min(END,t+4*HZ);g,F,S,opt,nvars=plan(m,stock,pending,t,horizon,plan_step,ca,de,offline,hold,integral);decisions+=1;maxvars=max(maxvars,nvars)
  # Integrate exactly at rate and arrival breakpoints. Stop truncates a planned interval; physical in-flight portions remain queued.
  for k,(lo,hi) in enumerate(zip(g[:-1],g[1:])):
   a=int(lo);b=min(int(hi),stop)
   if a>=stop:break
   assert t==a
   if offline and a>start:
    add=packet(m,a);stock+=add;total+=float(add.sum());maxstock=max(maxstock,float(np.max(stock-m['cap'])),0.);packet_log.append(dict(t=a,amount_m3=add.tolist()))
   ca,de=rates(m,a);fr=F[k].copy();sv=S[k].copy();dt=(b-a)/HZ;ar=incoming(pending,a,b,N);before=stock.copy();flow=fr*dt;service=sv*dt
   if strict:
    f0=flow.copy();s0=service.copy();flow=np.clip(flow,0.,ca*dt);service=np.clip(service,0.,de*dt);avail=stock+ar-m['reserve'];req=service.copy()
    for j,(u,v,cc,tau) in enumerate(E):req[u]+=flow[j]
    fac=np.ones(N);mask=req>0;fac[mask]=np.minimum(1.,np.maximum(0.,avail[mask])/req[mask]);service*=fac
    for j,(u,v,cc,tau) in enumerate(E):flow[j]*=fac[u]
    change=float(abs(flow-f0).sum()+abs(service-s0).sum());assert change<1e-7;repair+=change;fr=flow/dt;sv=service/dt
   stock+=ar
   for j,(u,v,cc,tau) in enumerate(E):
    stock[u]-=flow[j]
    if flow[j]>0:pending.append((a+DELAY,b+DELAY,v,float(fr[j])))
   stock-=service;delivered+=service;pending=[q for q in pending if q[1]>b];trans=sum(overlap(b,10**12,q[0],q[1])*q[3]/HZ for q in pending);mass=abs(float(stock.sum()+delivered.sum()+trans)-total)/max(1.,total);maxmass=max(maxmass,mass);maxcap=max(maxcap,float(np.max(flow-ca*dt)),0.);maxdem=max(maxdem,float(np.max(service-de*dt)),0.);maxreserve=max(maxreserve,float(np.max(m['reserve']-stock)),0.);maxstock=max(maxstock,float(np.max(stock-m['cap'])),0.);assert maxmass<G['mass_relative_max'] and maxcap<1e-7 and maxdem<G['demand_overshoot_m3_max'] and maxreserve<1e-7 and maxstock<1e-7
   segments.append(dict(a=a,b=b,stock0=before.tolist(),stock1=stock.tolist(),sent_rate_m3_s=fr.tolist(),served_rate_m3_s=sv.tolist(),arrival_m3=ar.tolist(),delivered_total_m3=delivered.tolist(),transit_m3=trans,total_input_m3=total));t=b
  assert t==stop
 add=packet(m,END);stock+=add;total+=float(add.sum());trans=sum(overlap(END,10**12,q[0],q[1])*q[3]/HZ for q in pending);assert abs(float(stock.sum()+delivered.sum()+trans)-total)<1e-7 and np.max(stock-m['cap'])<1e-7
 return dict(case=m['name'],planner_tick=plan_step,control_tick=control,offline=offline,served_m3=float(delivered.sum()),service_by_node_m3=delivered.tolist(),stock_m3=stock.tolist(),transit_m3=trans,supplied_m3=total,max_mass_relative=maxmass,max_capacity_violation_m3=maxcap,max_demand_violation_m3=maxdem,max_reserve_violation_m3=maxreserve,max_storage_violation_m3=maxstock,segments=segments,packet_log=packet_log,decisions=decisions,max_vars=maxvars,actual_qualified=False,**({'strict_repair_m3':repair} if strict else {})),time.perf_counter()-ts

if __name__=='__main__':
 lock();rows=[];audit=[];tim=[]
 cases=('normal','outage','demand_change','all_cut','dry','late','r23_handoff','irregular_outage','irregular_demand','interrupted_storage')
 for name in cases:
  if '--quick' in sys.argv and name not in ('outage','dry','irregular_outage'):continue
  m=model(name)
  for step in ((100,) if '--quick' in sys.argv else (100,50,25)):
   for offline in (True,False):
    a,t=run(m,step,offline=offline);rows.append(a);audit.append(dict(case=name,planner_step_s=step/HZ,control_step_s=CONTROL/HZ,offline=offline,served_m3=a['served_m3'],supplied_m3=a['supplied_m3'],stored_m3=sum(a['stock_m3']),transit_m3=a['transit_m3'],max_mass_relative=a['max_mass_relative'],max_capacity_violation_m3=a['max_capacity_violation_m3'],max_demand_violation_m3=a['max_demand_violation_m3'],max_reserve_violation_m3=a['max_reserve_violation_m3'],max_storage_violation_m3=a['max_storage_violation_m3'],decisions=a['decisions'],actual_qualified=False));tim.append(dict(case=name,planner_step_s=step/HZ,offline=offline,elapsed_s=t,max_vars=a['max_vars']));dump('DYNAMICS.json',rows);table('DYNAMICS-AUDIT.tsv',audit);table('TIMING.tsv',tim);print(name,step,offline,a['served_m3'],flush=True)
