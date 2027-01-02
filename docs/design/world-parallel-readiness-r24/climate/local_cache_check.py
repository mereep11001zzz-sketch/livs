"""Cold/warm/modified cache numeric equivalence, actual RHS and cache key."""
import os,tempfile,json,sys,numpy as np
from pathlib import Path
from run import geometry
from higher_curl import CubicQuadrature
from geometry_cache import install
from local_geometry_cache import install as local_install,cache_key
install();local_install()
P=Path(__file__).parent;l=int(sys.argv[1]);m=geometry(l,1250000)
with tempfile.TemporaryDirectory() as z:
 os.environ['LIVS_GEOM_CACHE']=z+'/pressure';os.environ['LIVS_LOCAL_CACHE']=z+'/local'
 a=CubicQuadrature(m,40/1250000);b=CubicQuadrature(m,40/1250000)
 assert a.local_face_cache['status']=='miss' and b.local_face_cache['status']=='hit' and b.local_circulation_cache['status']=='hit'
 def matrices(x):return x.C+x.VC+x.PS+[v for z in x.PV for v in z]
 def equal(x,y):return all(np.array_equal(getattr(v,k),getattr(w,k)) for v,w in zip(matrices(x),matrices(y)) for k in ('data','indices','indptr')) and np.array_equal(x.qweights,y.qweights)
 eq=equal(a,b);rng=np.random.default_rng(859);h=3000+20*rng.standard_normal(len(a.p));u=rng.standard_normal(a.p.shape);u-=np.sum(u*a.p,axis=1)[:,None]*a.p;bot=np.zeros(len(h));r1=a.rhs(h,u,bot);r2=b.rhs(h,u,bot);rhs=all(np.array_equal(x,y) for x,y in zip(r1,r2))
 p=Path(z+'/local')/(a.local_face_cache['key']+'.npz');p.write_bytes(p.read_bytes()+b'altered');c=CubicQuadrature(m,40/1250000);assert c.local_face_cache['status']=='miss';repair=equal(a,c)
 r=dict(level=l,cells=len(a.p),same_geometry=eq,same_actual_rhs=rhs,tampered_face_rebuilt=repair,circulation_warm_status=b.local_circulation_cache['status'],face_warm_status=b.local_face_cache['status'],tampered_face_status=c.local_face_cache['status'],circulation_bytes=a.local_circulation_cache['bytes'],face_bytes=a.local_face_cache['bytes'],circulation_key=a.local_circulation_cache['key'],face_key=a.local_face_cache['key'])
 (P/f'LOCAL-CACHE-CHECK-{l}.json').write_text(json.dumps(r,indent=2)+'\n');(P/f'LOCAL-CACHE-COST-{l}.json').write_text(json.dumps(dict(cold_circ=a.local_circulation_cache,warm_circ=b.local_circulation_cache,cold_face=a.local_face_cache,warm_face=b.local_face_cache,tampered_face=c.local_face_cache),indent=2)+'\n');print(r,flush=True)
