from r20_model import *
# R19 immutable reference implementation imported for same flow law and gates.
import importlib.util
spec=importlib.util.spec_from_file_location("r19_routing",P/"routing.py");ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
def project(states,lab):
 a=np.array(states);N=int(lab.max())+1
 return np.array([np.r_[np.bincount(lab.ravel(),weights=row[:-2],minlength=N),row[-2:]] for row in a])
if __name__=='__main__':
 opts=J(D/'PARTITION-CANDIDATES.json');rows=[];refs=[]
 for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
  z=fixtures()[name];lab=np.arange(z.size).reshape(z.shape)
  for mode,n in [('plain',0),('linear',2),('linear',8),('truth',0),('lower',8),('upper',8)]:
   a=ref.run(name,lab,sc,mode,n,128 if mode=='truth' else 64,.05,1e-9);refs.append(a)
  dump('FINE-MATCHED-REFERENCE.json',refs)
  for q in opts:
   if q['case']!=name or q['method']=='fine':continue
   for mode,n in [('linear',2),('linear',8),('truth',0)]:
    a=ref.run(name,np.array(q['labels']),sc,mode,n,128 if mode=='truth' else 64,.1,1e-9);r=next(x for x in refs if x['case']==name and x['mode']==mode and x['segments']==n)
    target=project(r['states_m3'],np.array(q['labels']));v=np.asarray(a['states_m3']);scale=a['stock_m3']+a['finite_input_m3']
    a.update(baseline=q['baseline'],method=q['method'],stock_nodes=int(np.max(q['labels']))+1,checkpoint_L1_relative=float(abs(v-target).sum(axis=1).max()/max(1.,scale)),service_absolute_error_m3=float(abs(a['served_m3']-r['served_m3'])),service_checkpoint_max_error_m3=float(abs(v[:,-1]-target[:,-1]).max()),matched_fine_service_m3=r['served_m3'],actual_qualified=False);rows.append(a)
   dump('MATCHED-REFINEMENT.json',rows);print(name,q['baseline'],q['method'],len(rows),flush=True)
 # Positive/negative matched tests for other topology; finite stock no hidden supply.
 for name in ('two_basin_flat_sill','drain_split','three_basin_saddles','single_outlet'):
  z=fixtures()[name];fine=np.arange(z.size).reshape(z.shape)
  q=next(x for x in opts if x['case']==name and x['baseline'] in ('neutral','fixed') and x['method']=='protected_equal_size2');lab=np.array(q['labels'])
  for sc in ('dry_denial','closed_demand','high_stock'):
   a=ref.run(name,fine,sc,'truth',0,128,.05,1e-9);b=ref.run(name,lab,sc,'truth',0,128,.05,1e-9)
   v=np.asarray(b['states_m3']);t=project(a['states_m3'],lab);scale=a['stock_m3']+a['finite_input_m3'];b.update(baseline=q['baseline'],method=q['method'],stock_nodes=int(lab.max())+1,checkpoint_L1_relative=float(abs(v-t).sum(axis=1).max()/max(1.,scale)),service_absolute_error_m3=abs(b['served_m3']-a['served_m3']),service_checkpoint_max_error_m3=float(abs(v[:,-1]-t[:,-1]).max()),matched_fine_service_m3=a['served_m3'],actual_qualified=False,supplemental=True);rows.append(b)
   refs.append(a)
   dump('MATCHED-REFINEMENT.json',rows);dump('FINE-MATCHED-REFERENCE.json',refs)
