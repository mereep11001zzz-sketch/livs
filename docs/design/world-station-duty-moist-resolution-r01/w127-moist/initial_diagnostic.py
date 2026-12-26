import numpy as np,json
from pathlib import Path
import solver as s, flow as F, tests as old
s.configure()
# Common fine initial state; project exactly onto each coarse cell.
fine_h=25;a,U=old.init(1600//fine_h,3200//fine_h);tot=F.totals(U,a);res=[]
for h in (200,100,50):
    n=h//fine_h; coarse=U.reshape(1600//h,n,3200//h,n,6).mean((1,3))
    ac,native=old.init(1600//h,3200//h)
    # Conservative E includes potential of subcells; parent center PE convention produces
    # a small subcell potential and kinetic offset, deliberately not corrected.
    c=F.totals(coarse,ac);v=F.totals(native,ac)
    res.append(dict(h=h,reference25m_v=tot['v'],native_v=v['v'],projected_v=c['v'],native_minus_ref=v['v']-tot['v'],projected_minus_ref=c['v']-tot['v'],conserved_projection_rel=max(abs(c[k]-tot[k])/max(1,abs(tot[k])) for k in ['M','W','E','tag'])))
Path('initial_diagnostic.json').write_text(json.dumps(res,indent=2)+'\n')
print(res)
