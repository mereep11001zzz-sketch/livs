"""Check the rig change independently of the lab, in game coordinates."""
from pathlib import Path
import numpy as np,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"thorax"))
from layers import parts

def check(prev,new):
 for tag in ('M','F','MX','FX'):
  a,old=parts(prev/(tag+'.bin'))
  b,now=parts(new/(tag+'.bin'))
  assert a.keys()==b.keys()
  assert {k for k in a if a[k]!=b[k]}=={'bones'}
  names=[k[0] for k in b['bones']]
  assert [(n,p)for n,p,x in a['bones']]==[(n,p)for n,p,x in b['bones']]
  pos=lambda m:np.array([r[2]for r in m['bones']])*1000.
  va,vb=pos(a),pos(b)
  delta=np.linalg.norm(va-vb,axis=1)
  sides='L' if tag.endswith('X') else 'LR'
  assert {names[i]for i in np.flatnonzero(delta>.001)}=={'Mcp0'+s for s in sides}
  error=0.
  for s in sides:
   ids=[names.index(k+'0'+s)for k in ['Digit','Mcp','Tip']]
   axes=[np.diff(v[ids],axis=0)for v in [va,vb]]
   error=max(error,np.abs(np.diff(np.linalg.norm(axes,axis=2),axis=0)).max())
   assert error<.001
  for i,(p,q) in enumerate(zip(old,now,strict=True)):
   for j in [1,3,4]:assert np.array_equal(p[j],q[j])
   assert p[2].keys()==q[2].keys()
   for k in p[2]:
    ix,d=p[2][k];iy,e=q[2][k]
    assert np.array_equal(ix,iy) and np.allclose(d,e,atol=.001), (tag,i,k)
   moved=np.linalg.norm(q[0]-p[0],axis=1)>.001
   if i==2:
    parts_moved={names[j]for j in q[3][moved,0]}
    assert parts_moved=={k+s for k in (['Digit0','Mcp0','Digit4'] if tag=='M' else ['Digit0','Mcp0']) for s in sides}
    print(tag,'internal vertices',sum(moved),'groups',sorted(parts_moved))
   else:assert not moved.any()
  print('PASS',tag,'rest joint displacement mm',round(delta.max(),4),'max neutral length error mm',round(error,6),'exterior, topology, weights and fields')
if __name__=='__main__':check(*map(Path,sys.argv[1:]))
