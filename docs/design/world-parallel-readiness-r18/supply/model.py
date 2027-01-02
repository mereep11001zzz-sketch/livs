from pathlib import Path
import numpy as np,csv,json,hashlib,os,sys,itertools
from collections import deque
from scipy.ndimage import label
D=Path(os.environ.get('R18_OUTPUT',Path(__file__).resolve().parent));D.mkdir(exist_ok=True,parents=True)
R=Path(__file__).resolve().parents[2];P=R/'parallel-r17/supply'
# Import frozen plateau code without running its main entry point; all outputs here.
sys.path.insert(0,str(P))
import topology as old
def J(p):return json.loads(p.read_text())
def H(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x):(D/n).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n')
def write(n,r):
 with (D/n).open('w') as f:
  w=csv.DictWriter(f,fieldnames=r[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(r)
def lock():
 names=['TRACK-SUMMARY.json','PLATEAU-FIXTURES.json','PLATEAU-PARTITION-SENSITIVITY.json','FINITE-DYNAMICS.json','SOURCE-TO-SUPPLY.json','SOURCE-DENIAL-CONTROLS.json','topology.py','dynamics.py','midpoint.py','TRACK-MANIFEST.json']
 md={x['path']:x['sha256'] for x in J(P/'TRACK-MANIFEST.json')['files']};r=[]
 for n in names:
  p=P/n;h=H(p)
  if n!='TRACK-MANIFEST.json':assert h==md[n]
  r.append(dict(path=str(p.relative_to(R)),sha256=h,bytes=p.stat().st_size))
 dump('source-lock.json',r)
# Work on the exact R17 synthetic fixture, and added small three-basin plateau.
def fixtures():
 x=old.fixtures();return {k:x[k] for k in ('two_basin_flat_sill','drain_split','three_basin_saddles','single_outlet')}
def path_valid(z,lab,roots):
 # Every cell must reach its own root along nonincreasing elevation, physical D4 only.
 for k,root in enumerate(roots):
  seen={int(root)};q=deque(seen)
  while q:
   i=q.popleft()
   for j in old.neighbors(i,z.shape,4):
    if j not in seen and lab.flat[j]==k and z.flat[j]>=z.flat[i]:seen.add(j);q.append(j)
  if len(seen)!=int((lab==k).sum()):return False
 return True
def alternatives(z):
 a,r,amb,_=old.plateau_route(z,4,'min');b,r2,amb2,_=old.plateau_route(z,4,'max')
 assert r==r2 and np.array_equal(amb,amb2)
 # Current frozen 2-basin ties have exactly two choices; 3 basin fixture D4 has none.
 ids=np.flatnonzero(amb);assert len(r)<=2 or len(ids)==0
 cases=[];invalid=[]
 for bits in itertools.product((0,1),repeat=len(ids)):
  c=a.copy()
  for i,bit in zip(ids,bits):c.flat[i]=b.flat[i] if bit else a.flat[i]
  name=''.join(map(str,bits)) or 'fixed'
  if path_valid(z,c,r):cases.append((name,c))
  else:invalid.append(name)
 return cases,invalid,ids,r
def neutral(z):
 a,r,amb,_=old.plateau_route(z,4,'min');out=a.copy();n=len(r)
 # Neutral ambiguous groups share only exact equal elevation and D4 adjacency; no guessed tie-flow ownership.
 st=np.array([[0,1,0],[1,1,1],[0,1,0]])
 for h in np.unique(z[amb]):
  c,k=label(amb&(z==h),st)
  for i in range(1,k+1):out[c==i]=n;n+=1
 assert np.all(out>=0)
 return out
def partition_graph(z,lab):
 # one stock per group, exact piecewise-linear cell storage; physical positive-width D4 faces only
 n=int(lab.max())+1
 if set(np.unique(lab))!=set(range(n)):raise ValueError("noncompact label")
 cur=[]
 for i in range(n):
  zz=z[lab==i];h=np.unique(zz);v=np.array([np.maximum(H-zz,0).sum() for H in h]);assert np.all(np.diff(v)>0)
  cur.append((h,v,len(zz)))
 fs={ij:np.array(v,float) for ij,v in old.faces(z,lab).items()}
 ext={}
 for y in range(z.shape[0]):ext.setdefault(int(lab[y,-1]),[]).append((float(z[y,-1]),1.))
 ext={i:np.array(v,float) for i,v in ext.items()}
 return cur,fs,ext
def stage(v,c):
 h,V,A=c
 if v<=0:return float(h[0])
 return float(np.interp(v,V,h) if v<V[-1] else h[-1]+(v-V[-1])/A)
def volume(h,c):
 H,V,A=c
 return float(np.interp(h,H,V) if h<=H[-1] else V[-1]+(h-H[-1])*A)
if __name__=='__main__':
 lock();out=[];audit=[]
 for name,z in fixtures().items():
  opts,bad,ids,roots=alternatives(z);n=neutral(z);assert len(opts)>0
  for tag,lab in opts:
   cur,fs,ext=partition_graph(z,lab)
   out.append(dict(case=name,partition=tag,labels=lab.tolist(),valid_nonincreasing_path=True,root_ids=roots,actual_qualified=False))
  audit.append(dict(case=name,cells=z.size,tied_cells=len(ids),all_candidate_combinations=len(opts)+len(bad),valid_partitions=len(opts),invalid_partitions=len(bad),invalid_ids=bad,neutral_stock_nodes=int(n.max())+1,actual_qualified=False))
  out.append(dict(case=name,partition='neutral',labels=n.tolist(),valid_nonincreasing_path=None,root_ids=roots,actual_qualified=False))
 dump('PARTITION-CANDIDATES.json',out);dump('PARTITION-AUDIT.json',audit)
