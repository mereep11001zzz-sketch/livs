from matched import *
import itertools
def groups(name,face,z):
 if face['external']:return 2
 x=face['a']%z.shape[1];return 0 if x==2 else 1
def face_completion(name,z,values,individual=False):
 fs=old.physical_faces(name,z);k=0;ans=[]
 for f in fs:
  g=dict(f)
  if f['amplitude_m']>0:
   a=values[k] if individual else values[groups(name,f,z)];k+=1;g['amplitude_m']=f['amplitude_m']*a
   t=np.array([0.,.5,1.]);assert np.array_equal(old.profile(g,t),old.profile(f,t))
  ans.append(g)
 return ans
if __name__=='__main__':
 candidates=J(D/'PARTITION-CANDIDATES.json');rows=[];ledger=[]
 for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
  z=fixtures()[name];fine=np.arange(z.size).reshape(z.shape);q=next(x for x in candidates if x['case']==name and x['baseline']=='neutral' and x['method']=='protected_equal_size2');coarse=np.array(q['labels']);n=2 if name=='two_basin_flat_sill' else 3
  cases=[('group_'+''.join(map(str,bits)),list(bits),False) for bits in itertools.product((0,1),repeat=n)]
  # Additional deterministic mixed per-face amplitudes, not a complete uncertainty space or probability model.
  k=sum(f['amplitude_m']>0 for f in old.physical_faces(name,z))
  rng=np.random.default_rng(920+len(z))
  cases += [(f'mixed_{i}',rng.choice([0.,.5,1.],size=k).tolist(),True) for i in range(8)]
  for tag,values,ind in cases:
   fs=face_completion(name,z,values,ind);ledger.append(dict(case=name,scenario=sc,completion=tag,grouped=not ind,amplitude_multipliers=values,synthetic_same_anchor=True,actual_measurement=False))
   ref.physical_faces=lambda name_,z_,fs=fs:fs
   for mode,nseg in [('truth',0),('linear',2),('linear',8)]:
    a=ref.run(name,fine,sc,mode,nseg,128 if mode=='truth' else 64,.05,1e-9);a.update(completion=tag,method='fine',actual_qualified=False);rows.append(a)
    b=ref.run(name,coarse,sc,mode,nseg,128 if mode=='truth' else 64,.05,1e-9);v=np.array(b['states_m3']);t=project(a['states_m3'],coarse);scale=a['stock_m3']+a['finite_input_m3'];b.update(completion=tag,method='protected_equal_size2',checkpoint_L1_relative=float(abs(v-t).sum(axis=1).max()/max(1.,scale)),service_error_m3=abs(b['served_m3']-a['served_m3']),actual_qualified=False);rows.append(b)
   dump('SAME-ANCHOR-FACE-ENSEMBLE.json',rows);dump('FACE-COMPLETION-LEDGER.json',ledger);print(name,tag,len(rows),flush=True)
