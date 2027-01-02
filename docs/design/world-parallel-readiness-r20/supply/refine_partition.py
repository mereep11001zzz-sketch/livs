from matched import *
# Keep all cells below the highest known synthetic critical crest individually;
# other cells retain equal-height size2 coarsening. This is a candidate, not a real observed-wet guarantee.
def low_refine(name,z,lab):
 f=old.physical_faces(name,z);crest=max([x['base_m']+x['amplitude_m'] for x in f if x['amplitude_m']>0] or [0.45])
 keep=protected(z,name)|set(int(i) for i in np.flatnonzero(z.ravel()<=crest));out=np.full(z.size,-1,int);n=0
 for i in sorted(keep):out[i]=n;n+=1
 for i in range(z.size):
  if out[i]>=0:continue
  out[i]=n
  for j in old.prev.old.neighbors(i,z.shape,4):
   if out[j]<0 and lab.flat[i]==lab.flat[j] and z.flat[i]==z.flat[j]:out[j]=n;break
  n+=1
 assert np.all(out>=0)
 return out.reshape(z.shape),crest
if __name__=='__main__':
 p=J(D/'PARTITION-CANDIDATES.json');rs=J(D/'FINE-MATCHED-REFERENCE.json');rows=[];defs=[]
 for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
  z=fixtures()[name]
  for tag in ('00000','11111','neutral'):
   q=next(x for x in p if x['case']==name and x['baseline']==tag and x['method']=='baseline');lab,crest=low_refine(name,z,np.array(q['labels']));defs.append(dict(case=name,baseline=tag,method='protected_low_equal_size2',labels=lab.tolist(),synthetic_crest_m=crest,stock_nodes=int(lab.max())+1,actual_qualified=False))
   for mode,n in [('linear',2),('linear',8),('truth',0)]:
    r=next(x for x in rs if x['case']==name and x['scenario']==sc and x['mode']==mode and x['segments']==n)
    a=ref.run(name,lab,sc,mode,n,128 if mode=='truth' else 64,.1,1e-9);t=project(r['states_m3'],lab);v=np.asarray(a['states_m3']);scale=a['stock_m3']+a['finite_input_m3'];a.update(baseline=tag,method='protected_low_equal_size2',stock_nodes=int(lab.max())+1,checkpoint_L1_relative=float(abs(v-t).sum(axis=1).max()/max(1.,scale)),service_absolute_error_m3=abs(a['served_m3']-r['served_m3']),service_checkpoint_max_error_m3=float(abs(v[:,-1]-t[:,-1]).max()),matched_fine_service_m3=r['served_m3'],actual_qualified=False);rows.append(a)
   dump('LOW-REFINEMENT.json',rows);dump('LOW-PARTITIONS.json',defs);print(name,tag,int(lab.max())+1,rows[-1]['checkpoint_L1_relative'],flush=True)
