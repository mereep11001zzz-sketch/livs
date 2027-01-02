from pathlib import Path
import os, sys, importlib.util, numpy as np, json, csv, hashlib
from scipy.integrate import solve_ivp
D=Path(os.environ.get('R21_OUTPUT',Path(__file__).resolve().parent));D.mkdir(parents=True,exist_ok=True)
R=Path(__file__).resolve().parents[2];P=R/'parallel-r20/supply';Q=R/'parallel-r19/supply'
sys.path.insert(0,str(Q));spec=importlib.util.spec_from_file_location('r19_routing',Q/'routing.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
def load(p):return json.loads(p.read_text())
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def table(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0],delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
G=load(P/'GATES.json')
def lock():
 files=['TRACK-MANIFEST.json','GATES.json','PARTITION-CANDIDATES.json','LOW-PARTITIONS.json','MATCHED-REFINEMENT.json','LOW-REFINEMENT.json','FINE-MATCHED-REFERENCE.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','SAME-ANCHOR-FACE-ENSEMBLE.json','ROBUST-DEMAND-CONTROLS.tsv','NINE-ANCHOR-DYNAMICS.json']; md={x['path']:x['sha256'] for x in load(P/'TRACK-MANIFEST.json')['files']};rows=[]
 for n in files:
  f=P/n;h=hashfile(f);assert n=='TRACK-MANIFEST.json' or h==md[n];rows.append(dict(path=str(f.relative_to(R)),sha256=h,bytes=f.stat().st_size))
 dump('source-lock.json',rows)
 sources=load(P/'SOURCE-TO-SUPPLY.json');assert len(sources)==60 and all(not x['qualified_source'] and x['actual_eligible_m3']==0 for x in sources)
 dump('SOURCE-TO-SUPPLY.json',[dict(x,source_id=x['source_id'].replace('R20-','R21-'),prior_source_id=x['source_id'],actual_qualification_changed=False) for x in sources]);dump('SOURCE-DENIAL-CONTROLS.json',load(P/'SOURCE-DENIAL-CONTROLS.json'))
 dump('GATES.json',G)
def rhs(name,lab,sc,mode,segments):
 c=ref.SCENARIOS[sc];cur,src,ink,ini,arr,ignored,critical=ref.setup(name,lab,mode,segments,128 if mode=='truth' else 64,c['stock']);N=len(cur);I,J,Z,W,E,EZ,EW=arr
 one=all(len(x)==1 for x in cur)
 # stage function uses capacity arrays; preserve reviewed solver's stage inversion.
 def f(v,rate,dem):
  q=np.maximum(v[:N],0.);h=np.array([ref.prev.stage(x,y) for x,y in zip(q,cur)]);dv=np.zeros(N)
  a=np.where(h[I]>=h[J],I,J);b=np.where(h[I]>=h[J],J,I);p=ref.K*W*np.maximum(h[a]-np.maximum(h[b],Z),0.)**1.5;p=np.where(q[a]>0,p,0.);dv=np.bincount(b,weights=p,minlength=N)-np.bincount(a,weights=p,minlength=N)
  out=0.
  if c['opened']:
   flux=ref.K*EW*np.maximum(h[E]-EZ,0.)**1.5;flux=np.where(q[E]>0,flux,0.);dv-=np.bincount(E,weights=flux,minlength=N);out=float(flux.sum())
  sv=min(dem,ref.COEFF*max(h[ink]-ref.INTAKE,0.)) if q[ink]>0 else 0.;dv[ink]-=sv;dv[src]+=rate
  return np.r_[dv,out,sv]
 return f,ini,critical

def residual_run(name,lab,scenario,mode,n,maxstep=.1,rtol=1e-9):
 z=ref.fixtures()[name];ids=lab.ravel();N=int(ids.max())+1;counts=np.bincount(ids);assert all(len(set(z.ravel()[ids==k]))==1 for k in range(N))
 cf,ini,critical=rhs(name,lab,scenario,mode,n);ff,fi,_=rhs(name,np.arange(z.size).reshape(z.shape),scenario,mode,n);assert critical==0
 weights=1/counts[ids]
 def lift(v):return np.r_[v[:N][ids]*weights,v[N:N+2]]
 # Conservative cooperative finite-volume ODE: one face flow increases with sender head, decreases with receiver head. L1 defect accumulation bounds exact lifted trajectory error under identical face law, exact integration and positivity. Numerical integral only an estimate here.
 c=ref.SCENARIOS[scenario];scale=max(1.,c['stock']+c['pulse']);v=np.r_[ini,0.,0.,0.];tra=[];evals=0
 for a,b,rate,dem in [(0,5,c['pulse']/10,0.),(5,10,c['pulse']/10,c['demand']),(10,40,0.,c['demand'])]:
  def f(t,x):
   d=cf(x,rate,dem);rr=ff(lift(x),rate,dem)-lift(d);return np.r_[d,abs(rr).sum()]
  times=ref.CP[(ref.CP>=a)&(ref.CP<=b)];s=solve_ivp(f,(a,b),v,t_eval=times,max_step=maxstep,rtol=rtol,atol=rtol*.01);assert s.success;evals+=s.nfev;tra.extend(s.y.T.tolist() if not tra else s.y.T.tolist()[1:]);v=s.y[:,-1]
 a=np.array(tra);fine=np.asarray([lift(x) for x in a]);sup=c['stock']+c['pulse']*np.minimum(ref.CP/10,1.);demand=c['demand']*np.maximum(ref.CP-5,0.);mass=float(np.max(abs(fine.sum(axis=1)-sup))/scale);assert mass<G['mass_relative_max'] and fine.min()>-1e-7 and np.max(fine[:,-1]-demand)<G['demand_overshoot_m3_max']
 return dict(case=name,scenario=scenario,mode=mode,segments=n,stock_nodes=N,fine_nodes=z.size,states_m3=a[:,:-1].tolist(),lifted_states_m3=fine.tolist(),defect_integral_m3=a[:,-1].tolist(),defect_max_m3=float(a[-1,-1]),mass_relative=mass,nfev=evals,scale_m3=scale,critical_internal_faces_ignored=critical,actual_qualified=False)

def main(quick=False):
 lock();opts=load(P/'PARTITION-CANDIDATES.json')+load(P/'LOW-PARTITIONS.json');refs=load(P/'FINE-MATCHED-REFERENCE.json');raw=load(P/'MATCHED-REFINEMENT.json')+load(P/'LOW-REFINEMENT.json');rows=[];aud=[]
 for q in raw:
  if q['method'] not in ('protected_equal','protected_equal_size2','protected_low_equal_size2'):continue
  if quick and not(q['baseline'] in ('neutral','fixed') and q['scenario']=='dry_denial'):continue
  matches=[x for x in refs if (x['case'],x['scenario'],x['mode'],x['segments'])==(q['case'],q['scenario'],q['mode'],q['segments'])];assert matches
  opt=next(x for x in opts if (x['case'],x['baseline'],x['method'])==(q['case'],q['baseline'],q['method']));lab=np.array(opt['labels']);a=residual_run(q['case'],lab,q['scenario'],q['mode'],q['segments']); fine=np.asarray(matches[0]['states_m3']);lift=np.asarray(a['lifted_states_m3']);error=np.abs(lift-fine).sum(axis=1);service=np.abs(lift[:,-1]-fine[:,-1]);bound=np.asarray(a['defect_integral_m3']);candidate=bound[-1]<=min(G['matched_checkpoint_L1_relative_max']*a['scale_m3'],G['matched_service_checkpoint_abs_m3_max']);oracle=(q['checkpoint_L1_relative']<=G['matched_checkpoint_L1_relative_max'] and q['service_checkpoint_max_error_m3']<=G['matched_service_checkpoint_abs_m3_max']);actual=bool(error.max()/a['scale_m3']<=G['matched_checkpoint_L1_relative_max'] and service.max()<=G['matched_service_checkpoint_abs_m3_max']);a.update(baseline=q['baseline'],method=q['method'],candidate=bool(candidate),oracle_projected_pass=bool(oracle),oracle_full_pass=actual,error_checkpoint_m3=error.tolist(),service_error_checkpoint_m3=service.tolist(),bound_minus_full_error_min_m3=float((bound-error).min()),fallback=not candidate,selected_actual_qualified=False);rows.append(a);aud.append(dict(case=q['case'],scenario=q['scenario'],baseline=q['baseline'],method=q['method'],mode=q['mode'],segments=q['segments'],stock_nodes=a['stock_nodes'],fine_nodes=a['fine_nodes'],integrated_defect_m3=a['defect_max_m3'],actual_full_l1_m3=float(error.max()),actual_service_max_m3=float(service.max()),bound_violation_m3=float(max(0.,(error-bound).max())),projected_prior_pass=oracle,full_pass=actual,estimator_pass=candidate,selected='coarse_verified' if candidate and actual else 'fine_fallback',actual_qualified=False));dump('RESIDUAL-CASES.json',rows);table('RESIDUAL-AUDIT.tsv',aud);print(len(rows),q['case'],q['method'],q['scenario'],candidate,actual,flush=True)
if __name__=='__main__':main('--quick' in sys.argv)
