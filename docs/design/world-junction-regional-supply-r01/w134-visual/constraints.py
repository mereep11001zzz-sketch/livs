import numpy as np,json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
W=P.parent
f=W/'w132-body/source/stage1__field-local__geometry.npz'
d=np.load(f); v=d['exterior_v']
rows=[]
for z in [.95,1.015,1.08]:
 q=v[np.isclose(v[:,2],z,atol=1e-10,rtol=0)]
 rows.append(dict(height_mm=z*1000,count=len(q),min_xyz_mm=(q.min(axis=0)*1000).tolist(),max_xyz_mm=(q.max(axis=0)*1000).tolist(),extent_mm=(np.ptp(q,axis=0)*1000).tolist()))
area=[.044,.08799785610153493,.05]
s=np.diff(area)/np.diff([.95,1.015,1.08])
out=dict(scope='fixed-p0 proxy not human measurement',source_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),rings=rows,exact_linear_area_hypothesis_m2=area,secant_area_slopes_m2_per_m=s.tolist(),exact_linear_area_slope_jump_m2_per_m=float(abs(s[1]-s[0])),secant_depth_slopes_mm_per_mm=(np.diff([r['extent_mm'][1] for r in rows])/65).tolist(),limitations=['exact piecewise-linear area and C1 area derivative at middle incompatible; old discrete tolerance is not exact linearity','fixed outer depth peak forces nonzero average slopes but does not prove a smooth surface impossible','internal support/volume and boundary complete ring shape are distinct constraints','no threshold for anatomy from proxy'])
(P/'fixed-constraint-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(out)
