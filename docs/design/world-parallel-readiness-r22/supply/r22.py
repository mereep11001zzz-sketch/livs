from pathlib import Path
import sys, os, hashlib, json,csv,time
from collections import deque
import numpy as np
from scipy.integrate import solve_ivp
D=Path(os.environ.get('R22_OUTPUT',Path(__file__).resolve().parent));D.mkdir(parents=True,exist_ok=True);R=Path(__file__).resolve().parents[2];P=R/'parallel-r21/supply';Q=R/'parallel-r20/supply';sys.path.insert(0,str(P));import r21 as old;import online as on
ref=old.ref;G=old.G

def load(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def table(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock():
 rows=[]
 for p,names in [(P,['TRACK-MANIFEST.json','GATES.json','r21.py','online.py','LOCAL-CASES.json','RESIDUAL-CASES.json','ONLINE-CASES.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','DEPENDENCY-LOCK.json']),(Q,['PARTITION-CANDIDATES.json','FINE-MATCHED-REFERENCE.json','SAME-ANCHOR-FACE-ENSEMBLE.json','ROBUST-DEMAND-CONTROLS.tsv','NINE-ANCHOR-DYNAMICS.json'])]:
  md={x['path']:x['sha256'] for x in load(p/'TRACK-MANIFEST.json')['files']}
  for n in names:
   f=p/n;h=H(f);assert n=='TRACK-MANIFEST.json' or h==md[n];rows.append(dict(path=str(f.relative_to(R)),sha256=h,bytes=f.stat().st_size))
 dump('source-lock.json',rows);dump('GATES.json',G)
 src=load(P/'SOURCE-TO-SUPPLY.json');assert len(src)==60 and all(not x['qualified_source'] and x['actual_eligible_m3']==0 for x in src);dump('SOURCE-TO-SUPPLY.json',[dict(x,source_id=x['source_id'].replace('R21-','R22-'),prior_source_id=x['source_id'],actual_qualification_changed=False) for x in src]);dump('SOURCE-DENIAL-CONTROLS.json',load(P/'SOURCE-DENIAL-CONTROLS.json'))

def reachable(z,faces,initial,finite_input,known_input):
 # Upper bound for any unit-area cell head z_i+sum(initial+all future finite inputs). Strictly positive-width contact required. Unknown input or crest => no pruning.
 z=np.asarray(z).ravel();V=float(np.sum(initial)+sum(finite_input.values()));N=len(z)
 if not known_input or any(f.get('base_m') is None or not np.isfinite(f['base_m']) for f in faces):return np.arange(N),dict(reason='unknown evidence',bound_m3=None)
 if V<=0:return np.array([],int),dict(reason='zero finite source',bound_m3=V)
 adj=[[] for _ in range(N)]
 for f in faces:
  a,b=f['a'],f['b'];h=f['base_m'];w=f['width_m']
  if b>=0 and w>0:adj[a].append((b,h));adj[b].append((a,h))
 seen=set(np.where(np.array(initial)>0)[0].tolist())|{i for i,v in finite_input.items() if v>0};queue=deque(sorted(seen))
 while queue:
  i=queue.popleft()
  for j,h in adj[i]:
   if j not in seen and z[i]+V>h:seen.add(j);queue.append(j)
 return np.array(sorted(seen),int),dict(reason='finite upper head',bound_m3=V)

def setup_vector(name,lab,sc,mode,n,allow_prune=True):
 z=ref.fixtures()[name];fine=np.arange(z.size).reshape(z.shape);c=ref.SCENARIOS[sc];cur,src,ink,ini,arr,ignored,critical=ref.setup(name,fine,mode,n,128 if mode=='truth' else 64,c['stock']);N=z.size;I,J,Z,W,E,EZ,EW=arr;faces=ref.physical_faces(name,z)
 act,pr=reachable(z,faces,ini,{src:c['pulse']},True);act=act if allow_prune else np.arange(N);idx=np.full(N,-1,int);idx[act]=np.arange(len(act));K=len(act);keep=(idx[I]>=0)&(idx[J]>=0);I,J,Z,W=idx[I[keep]],idx[J[keep]],Z[keep],W[keep];keep=idx[E]>=0;E,EZ,EW=idx[E[keep]],EZ[keep],EW[keep];zen=z.ravel()[act];src,ink=idx[src],idx[ink];counts=dict(face_quadrature=len(I)+len(E),active=K,fine=N)
 def lift(v):
  x=np.zeros(N+2);x[act]=v[:K];x[-2:]=v[-2:];return x
 def fn(v,rate,dem):
  q=np.maximum(v[:K],0.);h=zen+q
  a=np.where(h[I]>=h[J],I,J);b=np.where(h[I]>=h[J],J,I);p=ref.K*W*np.maximum(h[a]-np.maximum(h[b],Z),0.)**1.5;p=np.where(q[a]>0,p,0.);dv=np.bincount(b,weights=p,minlength=K)-np.bincount(a,weights=p,minlength=K);out=0.
  if c['opened']:
   flux=ref.K*EW*np.maximum(h[E]-EZ,0.)**1.5;flux=np.where(q[E]>0,flux,0.);dv-=np.bincount(E,weights=flux,minlength=K);out=float(flux.sum())
  sv=min(dem,ref.COEFF*max(h[ink]-ref.INTAKE,0.)) if ink>=0 and q[ink]>0 else 0.
  if ink>=0:dv[ink]-=sv
  if src>=0:dv[src]+=rate
  return np.r_[dv,out,sv]
 return fn,lift,ini[act],pr,counts

def run(name,lab,sc,mode,n,kind,step=.1,rtol=1e-9):
 z=ref.fixtures()[name];c=ref.SCENARIOS[sc];start=time.perf_counter();K=z.size
 if kind=='reference':
  f,ini,_=old.rhs(name,np.arange(z.size).reshape(z.shape),sc,mode,n);lift=lambda v:v;counts=dict(fine=K,active=K,face_quadrature=None);pr=dict(reason='scalar stage baseline',bound_m3=None)
 else:f,lift,ini,pr,counts=setup_vector(name,lab,sc,mode,n,allow_prune=kind=='preflight');K=len(ini)
 v=np.r_[ini,0.,0.];states=[lift(v).tolist()];evals=0
 if K==0:
  assert c['stock']==c['pulse']==0 and kind=='preflight';states+= [states[0]]*8
 else:
  for a,b,rate,dem in [(0,5,c['pulse']/10,0.),(5,10,c['pulse']/10,c['demand']),(10,40,0.,c['demand'])]:
   times=ref.CP[(ref.CP>=a)&(ref.CP<=b)];s=solve_ivp(lambda t,x:f(x,rate,dem),(a,b),v,t_eval=times,rtol=rtol,atol=rtol*.01,max_step=step);assert s.success;evals+=s.nfev;states.extend(lift(x).tolist() for x in s.y.T[1:]);v=s.y[:,-1]
 elapsed=time.perf_counter()-start;a=np.asarray(states);sup=c['stock']+c['pulse']*np.minimum(ref.CP/10,1);dem=c['demand']*np.maximum(ref.CP-5,0);mass=float(np.abs(a.sum(axis=1)-sup).max()/max(1.,sup[-1]));assert mass<G['mass_relative_max'] and a.min()>-1e-7 and np.max(a[:,-1]-dem)<G['demand_overshoot_m3_max']
 return dict(case=name,scenario=sc,mode=mode,segments=n,kind=kind,states_m3=states,nfev=evals,mass_relative=mass,**counts,**pr,actual_qualified=False),elapsed

def main(quick=False):
 lock();qs=load(P/'ONLINE-CASES.json');opts=load(Q/'PARTITION-CANDIDATES.json');refs=load(Q/'FINE-MATCHED-REFERENCE.json');rows=[];audit=[];bench=[]
 for q in qs:
  name,sc,mode,n=[q[k] for k in ('case','scenario','mode','segments')]
  if quick and not(sc=='dry_denial' or name=='two_basin_flat_sill' and sc=='closed_demand'):continue
  opt=next(x for x in opts if x['case']==name and x['method']=='protected_equal_size2' and x['baseline'] in ('neutral','fixed'));lab=np.array(opt['labels']);r=next(x for x in refs if (x['case'],x['scenario'],x['mode'],x['segments'])==(name,sc,mode,n));target=np.array(r['states_m3']);scale=max(1.,r['stock_m3']+r['finite_input_m3']);records=[];timings={}
  # The same interval schedule and solver tolerances for scalar and vector fine paths. Online timer is a separate R21 algorithm, same checkpoints and tolerances.
  for kind in ('reference','vector','preflight'):
   a,t=run(name,lab,sc,mode,n,kind);records.append(a);timings[kind]=t
  t=time.perf_counter();hy=on.online(name,lab,sc,mode,n);timings['R21_online']=time.perf_counter()-t;assert hy['states_m3']==q['states_m3']
  for a in records:
   b=np.array(a['states_m3']);err=float(np.abs(b-target).sum(axis=1).max());srv=float(np.abs(b[:,-1]-target[:,-1]).max());pass_=err/scale<=G['matched_checkpoint_L1_relative_max'] and srv<=G['matched_service_checkpoint_abs_m3_max'];audit.append(dict(case=name,scenario=sc,mode=mode,segments=n,kind=a['kind'],active=a['active'],fine=a['fine'],nfev=a['nfev'],full_L1_m3=err,service_error_m3=srv,mass_relative=a['mass_relative'],pass_=pass_,actual_qualified=False));assert pass_
  rows.extend(records);bench.append(dict(case=name,scenario=sc,mode=mode,segments=n,**timings,vector_speedup=timings['reference']/max(timings['vector'],1e-12),preflight_speedup=timings['reference']/max(timings['preflight'],1e-12),online_nfev=hy['nfev']));dump('DYNAMICS.json',rows);table('DYNAMICS-AUDIT.tsv',audit);table('TIMING.tsv',bench);print(len(rows),name,sc,mode,flush=True)
if __name__=='__main__':main('--quick' in sys.argv)
