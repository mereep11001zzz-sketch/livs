from pathlib import Path
import os,sys,hashlib,json,csv,time,math
from collections import deque
import numpy as np
D=Path(os.environ.get('R23_OUTPUT',Path(__file__).resolve().parent));D.mkdir(parents=True,exist_ok=True);R=Path(__file__).resolve().parents[2];P=R/'parallel-r22/supply';sys.path.insert(0,str(P));import r22 as old
G=old.G;K=float(old.ref.K);T=10.;CP=np.arange(0,T+1,2.);INTAKE=.45;SIZES=(16,32,64)
def load(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def table(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock():
 names=['TRACK-MANIFEST.json','GATES.json','r22.py','DYNAMICS.json','GROUP-DYNAMICS.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','REACHABILITY-CONTROLS.json','LATE-SWITCH-CONTROLS.json','source-lock.json'];md={x['path']:x['sha256'] for x in load(P/'TRACK-MANIFEST.json')['files']};rows=[]
 for n in names:
  f=P/n;h=H(f);assert n=='TRACK-MANIFEST.json' or h==md[n];rows.append(dict(path=str(f.relative_to(R)),sha256=h,bytes=f.stat().st_size))
 dump('source-lock.json',rows);dump('GATES.json',G);src=load(P/'SOURCE-TO-SUPPLY.json');assert len(src)==60 and all(not x['qualified_source'] and x['actual_eligible_m3']==0 for x in src);dump('SOURCE-TO-SUPPLY.json',[dict(x,source_id=x['source_id'].replace('R22-','R23-'),prior_source_id=x['source_id'],actual_qualification_changed=False) for x in src]);dump('SOURCE-DENIAL-CONTROLS.json',load(P/'SOURCE-DENIAL-CONTROLS.json'))

def geometry(n):
 # Synthetic regular grid; 4 patch elevations + finite variable areas (m²), true local capacity known by construction. Explicit positive width D4 faces.
 y,x=np.indices((n,n));base=(.08*((x+y)%5)+.02*((2*x+y)%3)).ravel();offset=np.array([0.,.05,.2,.5]);z=base[:,None]+offset;z[(x.ravel()+y.ravel())%7==0,1]=base[(x.ravel()+y.ravel())%7==0] # tie control
 A=(.8+.2*((x+2*y)%4)).ravel();area=A[:,None]*np.array([.15,.25,.3,.3]);ncell=n*n;u=[];v=[];h=[];w=[]
 for i in range(ncell):
  iy,ix=divmod(i,n)
  for j in (i+1 if ix<n-1 else -1,i+n if iy<n-1 else -1):
   if j<0:continue
   cross=(ix==n//2-1 and j==i+1);u.append(i);v.append(j);h.append(100. if cross else max(base[i],base[j])+.05);w.append(.6+.1*((i+j)%4))
 # Right boundary; actual external loss depends on water head.
 E=np.arange(n-1,ncell,n);Ez=base[E]+.1;Ew=np.full(n,.8)
 return dict(n=n,z=z,area=area,u=np.array(u),v=np.array(v),h=np.array(h),w=np.array(w),E=E,Ez=Ez,Ew=Ew,src=n*(n//2)+1,late=n*(n//2)+n-2,ink=n*(n//2)+2)

def prep(z,area):
 assert np.all(np.diff(z,axis=1)>=0) and np.all(area>0);A=np.cumsum(area,axis=1);V=np.c_[np.zeros(len(z)),np.cumsum(np.diff(z,axis=1)*A[:,:-1],axis=1)];return A,V

def stage_vector(q,z,area,A,V):
 q=np.maximum(q,0.);i=np.sum(q[:,None]>=V,axis=1)-1;j=np.arange(len(q));return z[j,i]+(q-V[j,i])/A[j,i]

def stage_scalar(q,z,area):
 # Independent cell-wise capacity inversion by increasing wet patch levels (not same knot arrays).
 out=[]
 for v,zz,aa in zip(q,z,area):
  v=max(0.,float(v));level=float(zz[0]);wet=float(aa[0]);k=1
  while k<len(zz):
   cap=(float(zz[k])-level)*wet
   if v<cap:break
   v-=cap;level=float(zz[k]);wet+=float(aa[k]);k+=1
  out.append(level+v/wet)
 return np.array(out)

def capacity(h,z,area):return np.sum(np.maximum(h[:,None]-z,0)*area,axis=1)

def reachable(g,ini,schedule,known=True,faces_known=True):
 N=len(ini);z,area=g['z'],g['area'];A,V=prep(z,area);total=float(sum(ini)+sum((b-a)*r for a,b,i,r in schedule));bounds=stage_vector(np.full(N,total),z,area,A,V)
 if not known or not faces_known:return np.arange(N),bounds,'unknown_keep_all'
 if total==0:return np.array([],int),bounds,'zero_source'
 seen=set(np.flatnonzero(ini>0).tolist())|{i for a,b,i,r in schedule if b>a and r>0};adj=[[] for _ in range(N)]
 for a,b,h,w in zip(g['u'],g['v'],g['h'],g['w']):
  if w>0:adj[a].append((b,h));adj[b].append((a,h))
 q=deque(sorted(seen))
 while q:
  i=q.popleft()
  for j,h in adj[i]:
   if j not in seen and bounds[i]>h:seen.add(j);q.append(j)
 return np.array(sorted(seen),int),bounds,'finite_stage_upper_bound'

def scenario(g,name):
 N=len(g['z']);ini=np.zeros(N);schedule=[];known=faces=True
 if name!='dry':ini[g['src']]=1.5;schedule.append((0.,2.,g['src'],.25))
 if name in ('delayed','unknown_input'):schedule.append((6.,8.,g['late'],.25));known=name!='unknown_input'
 if name=='unknown_face':faces=False
 return ini,schedule,known,faces

def run(g,name,method,dt):
 start=time.perf_counter();N=len(g['z']);ini,sch,known,faces=scenario(g,name);act,bound,why=reachable(g,ini,sch,known,faces) if method=='prune' else (np.arange(N),np.zeros(N),'full');M=len(act);ix=np.full(N,-1,int);ix[act]=np.arange(M);z=g['z'][act];area=g['area'][act];A,V=prep(z,area);keep=(ix[g['u']]>=0)&(ix[g['v']]>=0);U=ix[g['u'][keep]];W=ix[g['v'][keep]];Hh=g['h'][keep];width=g['w'][keep];keep=ix[g['E']]>=0;E=ix[g['E'][keep]];Ez=g['Ez'][keep];Ew=g['Ew'][keep];ink=ix[g['ink']];v=ini[act].copy();out=served=0.;records=[];massmax=reserve=0.;limiters=0;evals=0;stage_calls=0
 def stage(q):return stage_scalar(q,z,area) if method=='scalar' else stage_vector(q,z,area,A,V)
 def lift():
  a=np.zeros(N+2);a[act]=v;a[-2:]=[out,served];return a
 records.append(lift());qdt=int(round(T/dt));assert qdt*dt==T
 for k in range(qdt):
  t=k*dt;tt=t+dt
  if M==0:
   if tt in CP:records.append(lift())
   continue
  for a,b,i,r in sch:
   add=max(0.,min(tt,b)-max(t,a))*r
   if add>0:assert ix[i]>=0;v[ix[i]]+=add
  h=stage(v);evals+=1;stage_calls+=M;u=np.where(h[U]>=h[W],U,W);w=np.where(h[U]>=h[W],W,U);p=dt*K*width*np.maximum(h[u]-np.maximum(h[w],Hh),0.)**1.5;p=np.where(v[u]>0,p,0.);e=dt*K*Ew*np.maximum(h[E]-Ez,0.)**1.5;e=np.where(v[E]>0,e,0.);req=np.bincount(u,weights=p,minlength=M)+np.bincount(E,weights=e,minlength=M);fac=np.ones(M);mask=req>0;fac[mask]=np.minimum(1,v[mask]/req[mask]);limiters+=int((fac<1-1e-12).sum());p*=fac[u];e*=fac[E];v+=np.bincount(w,weights=p,minlength=M)-np.bincount(u,weights=p,minlength=M)-np.bincount(E,weights=e,minlength=M);assert v.min()>-1e-10;v=np.maximum(v,0);out+=float(e.sum())
  # Finite intake, with same reserve floor. Demand only after t=2s. No water created by demand.
  dem=.08*max(0.,tt-max(t,2.));sv=0.
  if ink>=0 and dem>0:
   cap=float(capacity(np.array([INTAKE]),z[ink:ink+1],area[ink:ink+1])[0]);hi=float(stage_vector(v[ink:ink+1],z[ink:ink+1],area[ink:ink+1],A[ink:ink+1],V[ink:ink+1])[0]);sv=min(dem,dt*1.2*max(hi-INTAKE,0.),max(0.,v[ink]-cap));v[ink]-=sv;served+=sv
   if sv>0:reserve=max(reserve,max(0.,INTAKE-float(stage_vector(v[ink:ink+1],z[ink:ink+1],area[ink:ink+1],A[ink:ink+1],V[ink:ink+1])[0])))
  sup=sum(ini)+sum(max(0.,min(tt,b)-a)*r for a,b,i,r in sch);massmax=max(massmax,abs(float(v.sum())+out+served-sup)/max(1.,sup));assert served<=.08*max(0.,tt-2)+G['demand_overshoot_m3_max']
  if tt in CP:records.append(lift())
 elapsed=time.perf_counter()-start;assert len(records)==len(CP);assert massmax<G['mass_relative_max'] and reserve<G['withdrawal_reserve_violation_m_max'];return dict(size=g['n'],scenario=name,method=method,dt_s=dt,active=M,fine=N,active_faces=len(U),stage_calls=stage_calls,steps=evals,donor_limit_count=limiters,mass_relative=massmax,reserve_violation_m=reserve,states_m3=np.asarray(records).tolist(),reason=why,actual_qualified=False),elapsed

def main(quick=False):
 lock();rows=[];audit=[];tim=[];cap=[]
 for n in ((16,) if quick else SIZES):
  g=geometry(n);A,V=prep(g['z'],g['area']);rng=np.random.default_rng(23+n)
  for v in (np.zeros(n*n),V[:,1],V[:,2],V[:,3],rng.random(n*n)*4.):
   s=stage_scalar(v,g['z'],g['area']);a=stage_vector(v,g['z'],g['area'],A,V);e=float(np.max(abs(s-a)));ce=float(np.max(abs(capacity(a,g['z'],g['area'])-v)));assert e<1e-12 and ce<1e-12;cap.append(dict(size=n,cells=n*n,stage_max_error_m=e,volume_max_error_m3=ce))
  for sc in (('dry','left','delayed','unknown_input','unknown_face') if n==16 else ('left','delayed','unknown_input')):
   if quick and sc not in ('dry','left','delayed'):continue
   rec=[];times={}
   for m in ('scalar','vector','prune'):
    a,t=run(g,sc,m,.125);rec.append(a);times[m]=t
   base=np.asarray(rec[0]['states_m3']);scale=max(1.,sum(base[-1]));
   for a in rec:
    v=np.asarray(a['states_m3']);e=float(abs(v-base).sum(axis=1).max());se=float(abs(v[:,-1]-base[:,-1]).max());passed=e/scale<G['matched_checkpoint_L1_relative_max'] and se<G['matched_service_checkpoint_abs_m3_max'];assert passed;audit.append(dict(size=n,scenario=sc,method=a['method'],active=a['active'],fine=a['fine'],active_faces=a['active_faces'],stage_calls=a['stage_calls'],steps=a['steps'],max_L1_m3=e,service_error_m3=se,mass_relative=a['mass_relative'],reserve_violation_m=a['reserve_violation_m'],pass_=passed,actual_qualified=False))
   rows.extend(rec);tim.append(dict(size=n,scenario=sc,**times,vector_speedup=times['scalar']/times['vector'],prune_speedup=times['scalar']/times['prune']));dump('DYNAMICS.json',rows);table('DYNAMICS-AUDIT.tsv',audit);table('TIMING.tsv',tim);table('CAPACITY-AUDIT.tsv',cap);print(n,sc,len(rows),flush=True)
if __name__=='__main__':main('--quick' in sys.argv)
