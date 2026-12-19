"""Prove exactly which skin and internal buffers were reused after reweighting."""
from pathlib import Path
import sys,numpy as np,hashlib,json
from layers import parts
def compare(a,b):
 for tag in ['M','F']:
  meta,left=parts(a/(tag+'.bin'))
  other,right=parts(b/(tag+'.bin'))
  assert meta==other
  for i,((v,t,d,k,w),(q,g,h,l,y)) in enumerate(zip(left,right)):
   assert np.array_equal(v,q) and np.array_equal(t,g) and d.keys()==h.keys()
   for name in d:
    assert all(np.array_equal(x,z) for x,z in zip(d[name],h[name]))
   changed=np.flatnonzero(np.any(k!=l,1)|np.any(w!=y,1))
   if i==3:
    expected=np.array([70*band+10*ring+j for band in [4,16,27,29,31,49,51,53] for ring in [4,5] for j in range(10)])
    assert np.array_equal(changed,expected)
   else:assert not changed.size
   print(tag,i,len(v),'points match',len(t),'triangles match',len(d),'sparse fields match, changed weight rows',len(changed))
 for tag in ['MX','FX','Growth','M1','M2','M3','F1','F2','F3','Oral']:
  assert (a/(tag+'.bin')).read_bytes()==(b/(tag+'.bin')).read_bytes()
  print(tag,'identical')
if __name__=='__main__':compare(*map(Path,sys.argv[-2:]))
