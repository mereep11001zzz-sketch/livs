from pathlib import Path
import numpy as np,csv,json,hashlib,os,sys
from collections import deque
D=Path(os.environ.get('R20_OUTPUT',Path(__file__).resolve().parent));D.mkdir(exist_ok=True,parents=True)
R=Path(__file__).resolve().parents[2];P=R/'parallel-r19/supply'
sys.path.insert(0,str(P));import face_model as old
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(n,rows):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def lock():
 names=['TRACK-SUMMARY.json','PHYSICAL-FACE-REGISTRY.tsv','SYNTHETIC-FACE-OBSERVATIONS.tsv','FACE-FLOW-BOUNDS.tsv','TOPOLOGY-FACE-SERVICE-ENVELOPE.tsv','CELLWISE-FACE-DYNAMICS.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','face_model.py','routing.py','finite.py','TRACK-MANIFEST.json']
 md={x['path']:x['sha256'] for x in J(P/'TRACK-MANIFEST.json')['files']};r=[]
 for n in names:
  f=P/n;h=H(f)
  if n!='TRACK-MANIFEST.json':assert h==md[n]
  r.append(dict(path=str(f.relative_to(R)),sha256=h,bytes=f.stat().st_size))
 dump('source-lock.json',r)
def fixtures():return old.fixtures()
def source_and_intake(z,name):
 if name=='single_outlet':return (2,2),(2,4)
 if name=='three_basin_saddles':return (2,1),(2,7)
 return (2,1),(2,5)
def protected(z,name):
 src,ink=source_and_intake(z,name);nx=z.shape[1]
 pts={src[0]*nx+src[1],ink[0]*nx+ink[1]}
 for f in old.physical_faces(name,z):
  if f['external']:pts.add(f['a'])
  if f['amplitude_m']>0:pts.add(f['a']);pts.update([f['b']] if f['b']>=0 else [])
 return pts
def partition(z,name,lab,method):
 if method=='baseline':return lab.copy()
 if method=='fine':return np.arange(z.size).reshape(z.shape)
 keep=protected(z,name)
 if method=='source_boundary':
  src,ink=source_and_intake(z,name);keep={src[0]*z.shape[1]+src[1],ink[0]*z.shape[1]+ink[1]}|{f['a'] for f in old.physical_faces(name,z) if f['external']}
 out=np.full(z.size,-1,int);n=0
 for i in range(z.size):
  if i in keep:out[i]=n;n+=1
 for i in range(z.size):
  if out[i]>=0:continue
  q=deque([i]);out[i]=n;members=[i]
  # D4 connected components; same original owner; optional same observed elevation.
  cap=2 if method=='protected_equal_size2' else z.size
  while q:
   j=q.popleft()
   for k in old.prev.old.neighbors(j,z.shape,4):
    if len(members)>=cap:break
    if out[k]>=0 or lab.flat[k]!=lab.flat[i]:continue
    if 'equal' in method and z.flat[k]!=z.flat[i]:continue
    out[k]=n;q.append(k);members.append(k)
  n+=1
 assert np.all(out>=0)
 return out.reshape(z.shape)
if __name__=='__main__':
 lock();opts=J(R/'parallel-r18/supply/PARTITION-CANDIDATES.json');rows=[];audit=[]
 methods=('baseline','source_boundary','protected','protected_equal','protected_equal_size2','fine')
 for name,z in fixtures().items():
  for tag in (('00000','11111','neutral') if name in ('two_basin_flat_sill','drain_split') else ('fixed',)):
   base=np.array(next(x for x in opts if x['case']==name and x['partition']==tag)['labels'])
   for mode in methods:
    lab=partition(z,name,base,mode);cur,fs,ext=old.prev.partition_graph(z,lab);faces=old.physical_faces(name,z);critical=sum(1 for f in faces if f['amplitude_m']>0 and f['b']>=0 and lab.flat[f['a']]==lab.flat[f['b']]);ignored=sum(1 for f in faces if f['b']>=0 and lab.flat[f['a']]==lab.flat[f['b']])
    if mode.startswith('protected'):assert critical==0
    for h in np.linspace(z.min(),z.max()+1,8):assert abs(sum(old.prev.volume(h,c) for c in cur)-float(np.maximum(h-z,0).sum()))<1e-10
    audit.append(dict(case=name,baseline=tag,method=mode,cells=z.size,stock_nodes=len(cur),internal_faces_ignored=ignored,hidden_lip_faces_ignored=critical,actual_qualified=False))
    rows.append(dict(case=name,baseline=tag,method=mode,labels=lab.tolist(),actual_qualified=False))
 dump('PARTITION-CANDIDATES.json',rows);write('PARTITION-AUDIT.tsv',audit)
