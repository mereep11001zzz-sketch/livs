import sys,json
from pathlib import Path
from spectral import Spectral,C
P=Path(__file__).parent;name=sys.argv[1];c=next(x for x in C['cases'] if x['name']==name);r,t=Spectral(30).run(c,1e-11);(P/f'FINE-{name}.json').write_text(json.dumps(r,indent=2)+'\n');(P/f'FINE-COST-{name}.json').write_text(json.dumps(dict(cpu_s=t),indent=2)+'\n');print(name,r['nfev'],r['mass_relative'],r['energy_relative'],r['pv_enstrophy_relative'],r['radial_velocity_max_m_s'],t,flush=True)
