"""Versioned exact pressure-geometry cache, not physical state.
Only numeric CSR + moment arrays and JSON metadata; no pickle or external data.
A hash mismatch is a cache miss, never a fallback to stale geometry.
"""
import hashlib,json,os,tempfile,time
from pathlib import Path
import numpy as np,scipy
from scipy.sparse import csr_matrix
from compatible_schur_exact import CompatibleSchurExact
from local_adjoint import Adj
P=Path(__file__).parent
SOURCES=['compatible_schur_exact.py','local_adjoint.py','local.py','cell_moments.py','run.py','base_r04.py','geometry_cache.py','GATES-FROZEN.json']
def digest_file(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def key(m,average,fraction):
 h=hashlib.sha256()
 for n in SOURCES:h.update((P/n).read_bytes())
 for n in ('p','a','b','A','L','theta','q0','q1','D'):
  x=np.ascontiguousarray(m[n]);h.update(n.encode());h.update(str(x.shape).encode());h.update(x.dtype.str.encode());h.update(x.tobytes())
 h.update(str((m['R'],average,fraction,np.__version__,scipy.__version__,os.getenv('OPENBLAS_NUM_THREADS'),os.getenv('OMP_NUM_THREADS'))).encode())
 return h.hexdigest()
_original=CompatibleSchurExact.__init__
def install():
 def wrapped(self,m,omega):
  root=os.getenv('LIVS_GEOM_CACHE')
  if not root:return _original(self,m,omega)
  start=time.process_time();root=Path(root);root.mkdir(parents=True,exist_ok=True);k=key(m,self.use_average,self.fraction);p=root/(k+'.npz');meta=root/(k+'.json');status='miss'
  try:
   r=json.loads(meta.read_text());assert r['key']==k and r['sha256']==digest_file(p)
   with np.load(p,allow_pickle=False) as z:
    F=csr_matrix((z['data'],z['indices'],z['indptr']),shape=tuple(z['shape']));M1=z['M1'];M2=z['M2'];M3=z['M3']
   assert F.shape==(len(m['a']),len(m['A'])) and M1.shape==(len(m['A']),3)
   Adj.__init__(self,m,omega);self.F=F;self.cell_moments=(M1,M2,M3);self.cell_diag=r['cell_diag'];self.diag=r['diag'];status='hit'
  except (OSError,ValueError,KeyError,AssertionError,TypeError):
   _original(self,m,omega)
   # Atomic publication; readers reject mismatches. No arbitrary code deserialization.
   with tempfile.NamedTemporaryFile(dir=root,suffix='.npz',delete=False) as f:tmp=Path(f.name)
   np.savez_compressed(tmp,data=self.F.data,indices=self.F.indices,indptr=self.F.indptr,shape=np.asarray(self.F.shape),M1=self.cell_moments[0],M2=self.cell_moments[1],M3=self.cell_moments[2]);r=dict(key=k,sha256=digest_file(tmp),cell_diag=self.cell_diag,diag=self.diag)
   with tempfile.NamedTemporaryFile(dir=root,suffix='.json',mode='w',delete=False) as f:json.dump(r,f);mt=Path(f.name)
   os.replace(tmp,p);os.replace(mt,meta)
  self.geometry_cache=dict(status=status,key=k,sha256=r['sha256'],bytes=p.stat().st_size,cpu_s=time.process_time()-start)
 CompatibleSchurExact.__init__=wrapped
