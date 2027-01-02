from pathlib import Path
import os,sys,hashlib,json,csv,time,math
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
D=Path(os.environ.get('R24_OUTPUT',Path(__file__).resolve().parent));D.mkdir(parents=True,exist_ok=True);R=Path(__file__).resolve().parents[2];P=R/'parallel-r23/supply';sys.path.insert(0,str(P));import r23 as old
G=old.G;T=10.
def load(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def table(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock():
 names=['TRACK-MANIFEST.json','GATES.json','r23.py','DYNAMICS.json','CONTINUOUS-REFERENCE.json','CONVERGENCE-AUDIT.tsv','REFINED-CONVERGENCE-AUDIT.tsv','REACHABILITY-AUDIT.tsv','NEGATIVE-CONTROLS.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json'];md={x['path']:x['sha256'] for x in load(P/'TRACK-MANIFEST.json')['files']};rows=[]
 for n in names:
  f=P/n;h=H(f);assert n=='TRACK-MANIFEST.json' or h==md[n];rows.append(dict(path=str(f.relative_to(R)),sha256=h,bytes=f.stat().st_size))
 dump('source-lock.json',rows);dump('GATES.json',G);src=load(P/'SOURCE-TO-SUPPLY.json');assert len(src)==60 and all(not x['qualified_source'] and x['actual_eligible_m3']==0 for x in src);dump('SOURCE-TO-SUPPLY.json',[dict(x,source_id=x['source_id'].replace('R23-','R24-'),prior_source_id=x['source_id'],actual_qualification_changed=False) for x in src]);dump('SOURCE-DENIAL-CONTROLS.json',load(P/'SOURCE-DENIAL-CONTROLS.json'))

def model(name):
 # Known synthetic tank/pipe network. Capacity in m3/s, travel delay physical seconds, no real qualification.
 N=5;E=[(0,1,1.,1.),(1,3,1.,1.),(0,2,1.,1.),(2,3,.7,1.),(2,4,.5,1.),(1,4,.5,1.),(1,2,.4,1.),(2,1,.4,1.)];ini=np.array([6.,0,0,0,0]);res=np.array([.5,0,0,0,0]);cap=np.array([20.,3.,3.,3.,3.]);events=[(4.,0,2.),(7.,0,1.)]
 if name=='dry':ini[:]=0;res[:]=0;events=[]
 if name=='late':ini[:]=0;res[:]=0;events=[(5.,0,4.)]
 if name=='r23_handoff':
  ini[:]=0;res[:]=0;events=[]
  rr=next(x for x in load(P/'CONTINUOUS-REFERENCE.json') if x['size']==64 and x['scenario']=='left');a=np.asarray(rr['states_m3']);# Only observed checkpoint increments may enter here, at observation time. No invented daily or inter-checkpoint source.
  for i,t in enumerate(old.CP[1:],1):events.append((float(t),0,float(max(0.,a[i,-1]-a[i-1,-1]))))
 return dict(name=name,N=N,E=E,initial=ini,reserve=res,cap=cap,events=events)
def rates(m,t):
 cap=np.array([e[2] for e in m['E']],float);d=np.zeros(m['N']);d[-2:]=[.7,.4];name=m['name']
 if name in ('outage','late','r23_handoff') and 3<=t<7:cap[1]=0.
 if name=='demand_change' and t>=4:d[-2:]=[.25,.85];cap[4]=.2 # changed service distribution and local transfer capacity
 if name=='all_cut' and t>=3:cap[[0,2]]=0.
 return cap,d

def packet(m,t):
 a=np.zeros(m['N'])
 for tt,i,v in m['events']:
  if tt==t:a[i]+=v
 return a

def lp(m,stock,arrivals,capacities,demands,inputs,dt,policy):
 N=m['N'];E=m['E'];M=len(E);Hh=len(capacities);delay=np.rint(np.array([e[3] for e in E])/dt).astype(int);assert np.all(delay>=1) and np.max(abs(delay*dt-np.array([e[3] for e in E])))<1e-10
 # f at interval k departs after current arrivals; appears exactly at k+delay. End stock is conserved. In-transit past horizon remains physical water.
 size=Hh*(M+2*N);width=M+2*N;row=[];col=[];val=[];b=[];bounds=[];obj=np.zeros(size)
 for k in range(Hh):
  for e in range(M):bounds.append((0,float(capacities[k][e]*dt)));obj[k*width+e]=1e-5*(1+.01*e)
  for i in range(N):bounds.append((float(m['reserve'][i]),float(m['cap'][i])))
  for i in range(N):bounds.append((0,float(demands[k][i]*dt)));obj[k*width+M+N+i]=-1.+1e-9*k
  for i in range(N):
   r=k*N+i;row.append(r);col.append(k*width+M+i);val.append(1.);row.append(r);col.append(k*width+M+N+i);val.append(1.)
   if k>0:row.append(r);col.append((k-1)*width+M+i);val.append(-1.)
   for j,(u,v,c,tau) in enumerate(E):
    if u==i:row.append(r);col.append(k*width+j);val.append(1.)
    if v==i and k>=delay[j]:row.append(r);col.append((k-delay[j])*width+j);val.append(-1.)
   b.append(float((stock[i] if k==0 else 0.)+arrivals[k,i]+inputs[k,i]))
 mat=coo_matrix((val,(row,col)),shape=(Hh*N,size)).tocsr();ur=[];uc=[];uv=[];ub=[]
 for k in range(Hh):
  for i in range(N):
   q=k*N+i;ur.extend([q,q]);uc.extend([k*width+M+i,k*width+M+N+i]);uv.extend([1.,1.]);ub.append(m['cap'][i])
   for j,(u,v,cc,tau) in enumerate(E):
    if u==i:ur.append(q);uc.append(k*width+j);uv.append(1.)
 umat=coo_matrix((uv,(ur,uc)),shape=(Hh*N,size)).tocsr();sol=linprog(obj,A_eq=mat,b_eq=np.array(b),A_ub=umat,b_ub=np.array(ub),bounds=bounds,method='highs');assert sol.success,sol.message;x=sol.x.reshape(Hh,width);return x[:,:M],x[:,M:M+N],x[:,M+N:],float(sol.fun),dict(vars=size,eq=Hh*N,iterations=sol.nit,policy=policy)

def run(m,dt,policy):
 N=m['N'];E=m['E'];M=len(E);Hh=int(round(T/dt));delay=np.rint(np.array([e[3] for e in E])/dt).astype(int);stock=m['initial'].copy();arr=np.zeros((Hh+max(delay)+1,N));flows=np.zeros((Hh,M));served=np.zeros((Hh,N));storage=[];transit=[];ledger=[];objs=[];maxmass=0.;maxcap=0.;maxdem=0.;maxres=0.;maxstock=0.;calls=0;ts=time.perf_counter()
 allcap=[];alldem=[];allinput=[]
 for k in range(Hh):
  cap,dem=rates(m,k*dt);allcap.append(cap);alldem.append(dem);allinput.append(packet(m,k*dt))
 allcap,alldem,allinput=map(np.array,(allcap,alldem,allinput));# final packet arrives at T and is retained, not prematurely served.
 if policy=='oracle':
  F,S,C,o,stat=lp(m,stock,arr[:Hh],allcap,alldem,allinput,dt,policy);calls=1;objs.append(stat)
 for k in range(Hh):
  stock+=arr[k]+allinput[k];arr[k]=0.;maxstock=max(maxstock,float(np.max(stock-m['cap'])),0.);assert maxstock<1e-7;cap=allcap[k].copy();dem=alldem[k]
  if policy=='clocked' and k%int(round(.5/dt))!=0:
   offset=k%int(round(.5/dt));F0=f[offset];C0=c[offset]
  elif policy!='oracle':
   look=min(Hh-k,int(round(4/dt)));future_arr=arr[k:k+look].copy();future_input=np.zeros((look,N));# Current capacity/demand only. Unknown future injections must not be assumed available.
   if policy=='fixed':cap[[3,5,6,7]]=0. # static preferred route; outage makes it unavailable, never exceed capacity.
   f,s,c,o,stat=lp(m,stock,future_arr,np.tile(cap,(look,1)),np.tile(dem,(look,1)),future_input,dt,policy);F0=f[0];C0=c[0];calls+=1;objs.append(stat)
  else:F0=F[k];C0=C[k]
  # Explicit ledger application independent of LP stock variables.
  for j,(u,v,cc,tau) in enumerate(E):
   stock[u]-=F0[j];arr[k+delay[j],v]+=F0[j]
  stock-=C0;flows[k]=F0;served[k]=C0;water=float(stock.sum()+arr.sum()+served[:k+1].sum());sup=float(m['initial'].sum()+allinput[:k+1].sum());mass=abs(water-sup)/max(1.,sup);maxmass=max(maxmass,mass);maxcap=max(maxcap,float(np.max(F0-allcap[k]*dt)),0.);maxdem=max(maxdem,float(np.max(C0-dem*dt)),0.);maxres=max(maxres,float(np.max(m['reserve']-stock)),0.);maxstock=max(maxstock,float(np.max(stock-m['cap'])),0.);assert stock.min()>-1e-7 and maxmass<G['mass_relative_max'] and maxcap<1e-7 and maxdem<G['demand_overshoot_m3_max'] and maxres<1e-7 and maxstock<1e-7
  storage.append(stock.tolist());transit.append(float(arr.sum()));ledger.append(dict(t=float((k+1)*dt),supplied=sup,stored=float(stock.sum()),in_transit=float(arr.sum()),served=float(served[:k+1].sum()),mass_relative=mass))
 stock+=arr[Hh]+packet(m,T);arr[Hh]=0;maxstock=max(maxstock,float(np.max(stock-m['cap'])),0.);assert maxstock<1e-7;sup=float(m['initial'].sum()+allinput.sum()+packet(m,T).sum());assert abs(stock.sum()+arr.sum()+served.sum()-sup)<1e-7
 return dict(case=m['name'],dt_s=dt,policy=policy,served_m3=float(served.sum()),service_by_node_m3=served.sum(axis=0).tolist(),final_stock_m3=stock.tolist(),in_transit_m3=float(arr.sum()),supplied_m3=sup,max_mass_relative=maxmass,max_capacity_violation_m3=maxcap,max_demand_violation_m3=maxdem,max_reserve_violation_m3=maxres,max_storage_violation_m3=maxstock,flows=flows.tolist(),served=served.tolist(),storage=storage,transit=transit,ledger=ledger,lp_calls=calls,max_lp_vars=max(x['vars'] for x in objs),actual_qualified=False),time.perf_counter()-ts

if __name__=='__main__':
 lock();rows=[];audit=[];timing=[];models=[]
 for name in ('normal','outage','demand_change','all_cut','dry','late','r23_handoff'):
  if '--quick' in sys.argv and name not in ('outage','dry','r23_handoff'):continue
  m=model(name);models.append({k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in m.items()});dts=(.5,) if '--quick' in sys.argv else (1.,.5,.25)
  for dt in dts:
   for policy in ('oracle','online','fixed'):
    a,t=run(m,dt,policy);rows.append(a);audit.append(dict(case=name,dt_s=dt,policy=policy,served_m3=a['served_m3'],supplied_m3=a['supplied_m3'],stored_m3=sum(a['final_stock_m3']),transit_m3=a['in_transit_m3'],max_mass_relative=a['max_mass_relative'],max_capacity_violation_m3=a['max_capacity_violation_m3'],max_demand_violation_m3=a['max_demand_violation_m3'],max_reserve_violation_m3=a['max_reserve_violation_m3'],lp_calls=a['lp_calls'],actual_qualified=False));timing.append(dict(case=name,dt_s=dt,policy=policy,elapsed_s=t,lp_calls=a['lp_calls'],max_lp_vars=a['max_lp_vars']));dump('DYNAMICS.json',rows);table('DYNAMICS-AUDIT.tsv',audit);table('TIMING.tsv',timing);dump('MODELS.json',models);print(name,dt,policy,a['served_m3'],flush=True)
