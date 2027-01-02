from matched import *
import adaptive,alias
import importlib.util
uspec=importlib.util.spec_from_file_location("r20_uncertainty",Path(__file__).resolve().parent/"uncertainty.py");uncertainty=importlib.util.module_from_spec(uspec);uspec.loader.exec_module(uncertainty)
O=Path(__file__).resolve().parent;rows=[]
for n in ('PARTITION-AUDIT.tsv','PARTITION-CANDIDATES.json','OBSERVATION-DETECTION.tsv','NINE-ANCHOR-ALIAS.tsv','source-lock.json'):
 rows.append(dict(test=n,exact=(D/n).read_bytes()==(O/n).read_bytes(),sha256=H(O/n)))
def check(tag,a,b):
 av=np.asarray(a['states_m3']);bv=np.asarray(b['states_m3']);exact=np.array_equal(av,bv);rows.append(dict(test=tag,exact=bool(exact),max_abs_m3=float(abs(av-bv).max())))
opts=J(O/'PARTITION-CANDIDATES.json');lo=J(O/'LOW-PARTITIONS.json');ref0=J(O/'FINE-MATCHED-REFERENCE.json');matched=J(O/'MATCHED-REFINEMENT.json');low=J(O/'LOW-REFINEMENT.json');ad=J(O/'ADAPTIVE-FINITE.json');unc=J(O/'SAME-ANCHOR-FACE-ENSEMBLE.json');led=J(O/'FACE-COMPLETION-LEDGER.json');ali=J(O/'NINE-ANCHOR-DYNAMICS.json')
for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
 z=fixtures()[name];fine=np.arange(z.size).reshape(z.shape)
 r=ref.run(name,fine,sc,'truth',0,128,.05,1e-9);target=next(x for x in ref0 if x['case']==name and x['scenario']==sc and x['mode']=='truth')
 check(name+'-fine',r,target)
 for method in ('baseline','protected_equal_size2','protected_low_equal_size2'):
  q=next(x for x in opts+lo if x['case']==name and x['baseline']=='neutral' and x['method']==method);lab=np.array(q['labels'])
  x=ref.run(name,lab,sc,'truth',0,128,.1,1e-9);b=next(x for x in matched+low if x['case']==name and x['scenario']==sc and x['baseline']=='neutral' and x['method']==method and x['mode']=='truth')
  check(name+'-'+method,x,b)
 x=adaptive.run(name,fine,sc,'truth',0,1e-5);b=next(x for x in ad if x['case']==name and x['scenario']==sc and x['method']=='fine' and x['mode']=='truth' and x['local_tolerance']==1e-5);check(name+'-adaptive',x,b)
 for tag in ('group_00' if name=='two_basin_flat_sill' else 'group_000','mixed_0'):
  l=next(x for x in led if x['case']==name and x['completion']==tag);fs=uncertainty.face_completion(name,z,l['amplitude_multipliers'],not l['grouped']);ref.physical_faces=lambda name,z,fs=fs:fs
  x=ref.run(name,fine,sc,'truth',0,128,.05,1e-9);b=next(x for x in unc if x['case']==name and x['completion']==tag and x['method']=='fine' and x['mode']=='truth');check(name+'-'+tag,x,b)
 ref.physical_faces=old.physical_faces
old.profile=alias.high
for name,sc in [('two_basin_flat_sill','limited_demand'),('drain_split','high_stock')]:
 z=fixtures()[name];lab=np.arange(z.size).reshape(z.shape);x=ref.run(name,lab,sc,'truth',0,256,.05,1e-9);b=next(x for x in ali if x['case']==name and x['method']=='fine' and x['mode']=='truth');check(name+'-nine-anchor-alias',x,b)
assert all(x['exact'] for x in rows),[x for x in rows if not x['exact']]
dump('SELECTED-REPLAY.json',rows)
