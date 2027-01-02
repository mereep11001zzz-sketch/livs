from r21 import *
def local(name,lab,sc,mode,n):
 z=ref.fixtures()[name];lab=lab.copy();history=[];c=ref.SCENARIOS[sc];scale=max(1.,c['stock']+c['pulse']);budget=min(G['matched_checkpoint_L1_relative_max']*scale,G['matched_service_checkpoint_abs_m3_max']);ff,_,_=rhs(name,np.arange(z.size).reshape(z.shape),sc,mode,n)
 while True:
  a=residual_run(name,lab,sc,mode,n);N=int(lab.max())+1;ids=lab.ravel();count=np.bincount(ids);cf,_,_=rhs(name,lab,sc,mode,n);weights=1/count[ids];score=np.zeros(N)
  for t,coarse,lifted in zip(ref.CP,a['states_m3'],a['lifted_states_m3']):
   rate=c['pulse']/10 if t<10 else 0.;dem=c['demand'] if t>=5 else 0.;d=cf(np.array(coarse),rate,dem);dd=ff(np.array(lifted),rate,dem)-np.r_[d[:N][ids]*weights,d[-2:]];score+=np.bincount(ids,weights=abs(dd[:-2]),minlength=N)
  score[count==1]=-1.;history.append(dict(labels=lab.tolist(),nodes=N,defect_m3=a['defect_max_m3'],split_scores_m3_per_s=score.tolist()))
  if a['defect_max_m3']<=budget or N==z.size:break
  # Scores prioritize but never certify. If all checkpoint signals miss the error, split all remaining groups.
  eligible=np.where(count>1)[0];k=int(eligible[np.argmax(score[eligible])]);to_split=eligible.tolist() if score[k]<=0 else [k];history[-1]['split_groups']=to_split
  nxt=N
  for k in to_split:
   for i in np.where(ids==k)[0][1:]:lab.flat[i]=nxt;nxt+=1
  assert nxt>N
 return a,history
if __name__=='__main__':
 refs=load(P/'FINE-MATCHED-REFERENCE.json');opts=load(P/'PARTITION-CANDIDATES.json');rows=[];audit=[]
 for name,sc,mode,n in [('two_basin_flat_sill','limited_demand','truth',0),('drain_split','high_stock','truth',0),('three_basin_saddles','closed_demand','truth',0),('single_outlet','high_stock','truth',0)]:
  if '--quick' in sys.argv and name!='two_basin_flat_sill':continue
  q=next(x for x in opts if x['case']==name and x['method']=='protected_equal_size2' and x['baseline'] in ('neutral','fixed'));lab=np.asarray(q['labels']);a,h=local(name,lab,sc,mode,n);r=next(x for x in refs if (x['case'],x['scenario'],x['mode'],x['segments'])==(name,sc,mode,n));t=np.asarray(r['states_m3']);ar=np.asarray(a['lifted_states_m3']);e=np.abs(ar-t).sum(axis=1);se=np.abs(ar[:,-1]-t[:,-1]);p=bool(e.max()/a['scale_m3']<=G['matched_checkpoint_L1_relative_max'] and se.max()<=G['matched_service_checkpoint_abs_m3_max']);a.update(history=h,full_gate_pass=p,full_error_m3=e.tolist(),service_error_m3=se.tolist());rows.append(a);audit.append(dict(case=name,scenario=sc,starting_nodes=h[0]['nodes'],final_nodes=a['stock_nodes'],fine_nodes=a['fine_nodes'],attempts=len(h),initial_defect_m3=h[0]['defect_m3'],final_defect_m3=a['defect_max_m3'],actual_full_error_m3=float(e.max()),actual_service_error_m3=float(se.max()),full_gate_pass=p,actual_qualified=False));dump('LOCAL-CASES.json',rows);table('LOCAL-AUDIT.tsv',audit);print(name,a['stock_nodes'],a['fine_nodes'],p,flush=True)
