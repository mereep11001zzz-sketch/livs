"""Independent P2 broad-latitude diffusion isolation, actual grid operator."""
import numpy as np,json
from coupled import Grid
from pathlib import Path
g=Grid(10,20,21600);initial=np.broadcast_to(1.+(3*np.sin(g.lat[:,None])**2-1)/2,(10,20)).copy();c=initial-initial.mean();rows=[]
for kind,K in [('zero',0.),('R05 lower',160000.),('R05 upper',256000.),('R05 vapor',112000.),('R06 scaled lower',160000*(1250/6371)**2),('R06 scaled upper',256000*(1250/6371)**2),('R06 scaled vapor',112000*(1250/6371)**2)]:
 x=initial.copy()
 for _ in range(120):x=g.diffusion(x,K)
 rows.append({'label':kind,'K_m2s':K,'contrast_retained_percent':float(100*np.sum((x-x.mean())*c)/np.sum(c*c)),'mean_residual':float(x.mean()-initial.mean())})
r={'scope':'30world days, fixed 10x20 P2 pattern, diffusion only (no radiation/advection/water/exchange)','rows':rows}
Path('diffusion-contrast.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
