import numpy as np,json
from pathlib import Path
from run import geometry
from krylov_pv import KrylovPV
from geometry_cache import install
from local_geometry_cache import install as install_local
install();install_local()
P=Path(__file__).parent;M=KrylovPV(geometry(2,1250000),40/1250000);h=np.full(len(M.p),3000.);u=np.zeros_like(M.p);bot=np.zeros(len(h));dh,du=M.rhs(h,u,bot)
r=dict(rest_exact=bool(np.all(dh==0) and np.all(du==0)),finite=bool(np.isfinite(dh).all() and np.isfinite(du).all()),degenerate_constraint_observed=M.pv_stats.get('degenerate_constraints',0),unresolved_tendency=M.pv_stats['corrected_enstrophy_tendency_max'])
(P/'DEGENERATE-CHECK.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
