"""Exact local circulation and face quadrature cache, numeric CSR only.
Key is tied to pressure geometry, source bytes, degree and library/thread settings.
No physical state or reference fields; content SHA and structure validation.
"""
import os,hashlib,json,tempfile,time
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from geometry_cache import key,digest_file
from local_circulation import LocalCirculation
from compatible_schur_exact import CompatibleSchurExact
from quadrature_flux import QuadraturePV
from product_transport import ReducedPV
import base_r04 as base
P=Path(__file__).parent
def cache_key(m,self,kind):
 h=hashlib.sha256(key(m,self.use_average,self.fraction).encode())
 for n in ('local_circulation.py','curl_schur_exact.py','quadrature_flux.py','local_geometry_cache.py'):h.update((P/n).read_bytes())
 h.update(str((kind,self.degree if kind=='circulation' else 2)).encode())
 return h.hexdigest()
def read(root,k,shape,count):
 p=root/(k+'.npz');r=json.loads((root/(k+'.json')).read_text());assert r['key']==k and r['sha256']==digest_file(p) and r['count']==count
 with np.load(p,allow_pickle=False) as z:
  out=[]
  for i in range(count):
   a=csr_matrix((z[f'd{i}'],z[f'i{i}'],z[f'p{i}']),shape=shape)
   assert a.has_sorted_indices and np.isfinite(a.data).all();out.append(a)
  extra={n:z[n].copy() for n in z.files if not n.startswith(('d','i','p'))}
 return out,extra,r,p
def write(root,k,mat,extra,diag):
 a=dict(extra)
 for i,x in enumerate(mat):a[f'd{i}']=x.data;a[f'i{i}']=x.indices;a[f'p{i}']=x.indptr
 with tempfile.NamedTemporaryFile(dir=root,suffix='.npz',delete=False) as f:t=Path(f.name)
 np.savez_compressed(t,**a);r=dict(key=k,sha256=digest_file(t),count=len(mat),diag=diag)
 with tempfile.NamedTemporaryFile(dir=root,suffix='.json',mode='w',delete=False) as f:json.dump(r,f);mt=Path(f.name)
 p=root/(k+'.npz');os.replace(t,p);os.replace(mt,root/(k+'.json'));return r,p
def install():
 o1=LocalCirculation.__init__;o2=QuadraturePV.__init__
 def circ(self,m,omega):
  loc=os.getenv('LIVS_LOCAL_CACHE')
  if not loc or len(m['A'])>2562:return o1(self,m,omega)
  root=Path(loc);root.mkdir(parents=True,exist_ok=True);k=cache_key(m,self,'circulation');t=time.process_time();shape=(len(m['a']),len(m['A']));status='miss'
  try:
   mat,extra,r,p=read(root,k,shape,6);CompatibleSchurExact.__init__(self,m,omega);self.f=2*omega*(self.cell_moments[0]@base.axis);self.C=mat[:3];self.VC=mat[3:];self.curl_geometry_diag=r['diag']['scalar'];self.vector_diag=r['diag']['vector'];status='hit'
  except (OSError,ValueError,KeyError,AssertionError,TypeError):
   o1(self,m,omega);r,p=write(root,k,self.C+self.VC,{},dict(scalar=self.curl_geometry_diag,vector=self.vector_diag))
  self.local_circulation_cache=dict(status=status,key=k,bytes=p.stat().st_size,sha256=r['sha256'],cpu_s=time.process_time()-t)
 def face(self,m,omega):
  loc=os.getenv('LIVS_LOCAL_CACHE')
  if not loc or len(m['A'])>2562:return o2(self,m,omega)
  root=Path(loc);root.mkdir(parents=True,exist_ok=True);k=cache_key(m,self,'face');t=time.process_time();shape=(len(m['a']),len(m['A']));status='miss'
  try:
   mat,extra,r,p=read(root,k,shape,12);ReducedPV.__init__(self,m,omega);self.PS=mat[:3];self.PV=[mat[3+j*3:6+j*3] for j in range(3)];self.qweights=extra['weights'];self.null_diag.update(r['diag']);status='hit'
  except (OSError,ValueError,KeyError,AssertionError,TypeError):
   o2(self,m,omega);r,p=write(root,k,self.PS+[x for z in self.PV for x in z],dict(weights=self.qweights),{k:v for k,v in self.null_diag.items() if k.startswith('face_quad')})
  self.local_face_cache=dict(status=status,key=k,bytes=p.stat().st_size,sha256=r['sha256'],cpu_s=time.process_time()-t)
 LocalCirculation.__init__=circ;QuadraturePV.__init__=face
