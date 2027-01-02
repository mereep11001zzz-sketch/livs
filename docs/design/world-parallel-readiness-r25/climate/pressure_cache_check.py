"""Independent cache cold/warm/tampered source and physical equivalence test.
No cache file is part of the production evidence; hashes and deterministic rebuild are.
"""
import os,tempfile,json,sys,numpy as np
from pathlib import Path
from run import geometry
from geometry_cache import install,key
install()
from compatible_schur_exact import AverageSchurExact
import base_r04 as b
P=Path(__file__).parent;l=int(sys.argv[1]);R=1250000;m=geometry(l,R)
with tempfile.TemporaryDirectory() as z:
 os.environ['LIVS_GEOM_CACHE']=z
 a=AverageSchurExact(m,40/R);d1=a.geometry_cache
 c=AverageSchurExact(m,40/R);d2=c.geometry_cache
 assert d1['status']=='miss' and d2['status']=='hit'
 eq=lambda a,b:bool(np.array_equal(a,b))
 same=all(eq(getattr(a.F,k),getattr(c.F,k)) for k in ['data','indices','indptr']) and all(eq(x,y) for x,y in zip(a.cell_moments,c.cell_moments)) and a.diag==c.diag
 rng=np.random.default_rng(118);h=3000+50*rng.standard_normal(len(a.p));u=rng.standard_normal(a.p.shape);u-=np.sum(u*a.p,axis=1)[:,None]*a.p;bot=np.zeros(len(h));r1=a.rhs(h,u,bot);r2=c.rhs(h,u,bot);rhs_equal=all(eq(x,y) for x,y in zip(r1,r2))
 p=Path(z)/(d1['key']+'.npz');p.write_bytes(p.read_bytes()+b'altered')
 d=AverageSchurExact(m,40/R);d3=d.geometry_cache;assert d3['status']=='miss'
 repaired=all(eq(getattr(a.F,k),getattr(d.F,k)) for k in ['data','indices','indptr'])
 changed=dict(m);changed['A']=m['A'].copy();changed['A'][0]*=1.0001;keydiff=key(changed,True,a.fraction)!=d1['key']
 r=dict(level=l,cells=len(a.p),cold_status=d1['status'],warm_status=d2['status'],tampered_status=d3['status'],identical_geometry=same,identical_rhs=rhs_equal,tampered_rebuild_equal=repaired,geometry_change_invalidates=keydiff,source_key=d1['key'],cache_bytes=d1['bytes'])
 (P/f'PRESSURE-CACHE-CHECK-{l}.json').write_text(json.dumps(r,indent=2)+'\n')
 (P/f'PRESSURE-CACHE-COST-{l}.json').write_text(json.dumps(dict(cold=d1,warm=d2,tampered=d3),indent=2)+'\n');print(r,d1,d2,flush=True)
