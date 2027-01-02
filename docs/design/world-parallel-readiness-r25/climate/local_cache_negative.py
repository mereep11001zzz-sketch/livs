import os,tempfile,json,numpy as np
from pathlib import Path
from run import geometry
from higher_curl import CubicQuadrature
from quadrature_flux import QuadraturePV
from geometry_cache import install
from local_geometry_cache import install as local_install
install();local_install()
P=Path(__file__).parent;m=geometry(2,1250000)
with tempfile.TemporaryDirectory() as z:
 os.environ['LIVS_GEOM_CACHE']=z+'/pressure';os.environ['LIVS_LOCAL_CACHE']=z+'/local'
 a=CubicQuadrature(m,40/1250000);b=QuadraturePV(m,40/1250000)
 distinct=a.local_circulation_cache['key']!=b.local_circulation_cache['key'];sameface=a.local_face_cache['key']==b.local_face_cache['key']
 p=Path(z+'/local')/(a.local_circulation_cache['key']+'.npz');p.write_bytes(p.read_bytes()+b'corrupt');c=CubicQuadrature(m,40/1250000)
 eq=all(np.array_equal(getattr(x,k),getattr(y,k)) for x,y in zip(a.C+a.VC,c.C+c.VC) for k in ('data','indices','indptr'))
 r=dict(circulation_degree_separate=distinct,face_degree_independent=sameface,tampered_circulation_miss=c.local_circulation_cache['status']=='miss',tampered_circulation_rebuild_equal=eq)
 (P/'LOCAL-CACHE-NEGATIVE.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
