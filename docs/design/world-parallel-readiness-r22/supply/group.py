from r22 import *
# Exact stage evaluation of equal-height groups. Geometry and all physical faces preserved from R21 per group.
def group_run(name,lab,sc,mode,n,vector=True):
 c=ref.SCENARIOS[sc];z=ref.fixtures()[name];N=int(lab.max())+1;ids=lab.ravel();count=np.bincount(ids);elev=np.array([z.ravel()[ids==i][0] for i in range(N)]);assert np.all(z.ravel()==elev[ids]);start=time.perf_counter();cur,src,ink,ini,arr,ignored,critical=ref.setup(name,lab,mode,n,128 if mode=='truth' else 64,c['stock']);assert critical==0 and count[src]==count[ink]==1;I,J,Z,W,E,EZ,EW=arr
 if vector:
  def f(v,rate,dem):
   q=np.maximum(v[:N],0.);h=elev+q/count;a=np.where(h[I]>=h[J],I,J);b=np.where(h[I]>=h[J],J,I);p=ref.K*W*np.maximum(h[a]-np.maximum(h[b],Z),0.)**1.5;p=np.where(q[a]>0,p,0.);dv=np.bincount(b,weights=p,minlength=N)-np.bincount(a,weights=p,minlength=N);out=0.
   if c['opened']:
    flux=ref.K*EW*np.maximum(h[E]-EZ,0.)**1.5;flux=np.where(q[E]>0,flux,0.);dv-=np.bincount(E,weights=flux,minlength=N);out=float(flux.sum())
   sv=min(dem,ref.COEFF*max(h[ink]-ref.INTAKE,0.)) if q[ink]>0 else 0.;dv[ink]-=sv;dv[src]+=rate;return np.r_[dv,out,sv]
 else:f,_,_=old.rhs(name,lab,sc,mode,n)
 v=np.r_[ini,0.,0.];states=[v.tolist()];evals=0
 for a,b,rate,dem in [(0,5,c['pulse']/10,0.),(5,10,c['pulse']/10,c['demand']),(10,40,0.,c['demand'])]:
  times=ref.CP[(ref.CP>=a)&(ref.CP<=b)];s=solve_ivp(lambda t,x:f(x,rate,dem),(a,b),v,t_eval=times,rtol=1e-9,atol=1e-11,max_step=.1);assert s.success;evals+=s.nfev;states.extend(s.y.T[1:].tolist());v=s.y[:,-1]
 elapsed=time.perf_counter()-start;a=np.asarray(states);fine=np.c_[a[:,:N][:,ids]/count[ids],a[:,-2:]];sup=c['stock']+c['pulse']*np.minimum(ref.CP/10,1);dem=c['demand']*np.maximum(ref.CP-5,0);mass=float(np.abs(a.sum(axis=1)-sup).max()/max(1.,sup[-1]));assert mass<G['mass_relative_max'] and a.min()>-1e-7 and np.max(a[:,-1]-dem)<G['demand_overshoot_m3_max'];return dict(states=fine.tolist(),nfev=evals,nodes=N,mass_relative=mass,actual_qualified=False),elapsed
if __name__=='__main__':
 cases=load(P/'LOCAL-CASES.json');rows=[];audit=[];bench=[];refs=load(Q/'FINE-MATCHED-REFERENCE.json')
 for x in cases:
  name,sc,mode,n=[x[k] for k in ('case','scenario','mode','segments')];lab=np.asarray(x['history'][-1]['labels']);r=next(q for q in refs if (q['case'],q['scenario'],q['mode'],q['segments'])==(name,sc,mode,n));fine=np.array(r['states_m3']);scale=max(1.,r['stock_m3']+r['finite_input_m3']);rec=[];times=[]
  for vec in (False,True):
   a,t=group_run(name,lab,sc,mode,n,vec);rec.append(a);times.append(t)
  a,b=rec;err=float(np.abs(np.asarray(b['states'])-fine).sum(axis=1).max());srv=float(np.abs(np.asarray(b['states'])[:,-1]-fine[:,-1]).max());diff=float(np.abs(np.array(a['states'])-np.array(b['states'])).sum(axis=1).max());pass_=err/scale<=G['matched_checkpoint_L1_relative_max'] and srv<=G['matched_service_checkpoint_abs_m3_max'];assert pass_ and diff<1e-6
  rows.append(dict(case=name,scenario=sc,mode=mode,segments=n,labels=lab.tolist(),scalar=a,vector=b,actual_qualified=False));audit.append(dict(case=name,scenario=sc,group_nodes=b['nodes'],fine_nodes=lab.size,scalar_nfev=a['nfev'],vector_nfev=b['nfev'],scalar_vector_max_L1_m3=diff,full_L1_m3=err,service_error_m3=srv,pass_=pass_,actual_qualified=False));bench.append(dict(case=name,scalar_s=times[0],vector_s=times[1],speedup=times[0]/times[1]));dump('GROUP-DYNAMICS.json',rows);table('GROUP-AUDIT.tsv',audit);table('GROUP-TIMING.tsv',bench);print(name,b['nodes'],diff,flush=True)
