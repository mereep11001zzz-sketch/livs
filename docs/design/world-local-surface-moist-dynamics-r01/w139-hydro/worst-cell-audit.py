import runpy,json,numpy as np
from pathlib import Path
P=Path('w139-hydro');d=runpy.run_path(str(P/'old-common.py'));r=json.loads((P/'old-excess-diagnostic.json').read_text())['diag'];m=r['max'];j=m['season'];i=m['coarse_index'];H=d['CH'];W=d['CW'];y,x=divmod(i,W);F=d['fields'][j];advect=d['advect'];L=d['L'];tr=np.ones((H,W))
for k in range(128):tr=advect(tr,F['flows'],F['polarmix'])
p=[]
for yy in range(max(0,y-1),min(H,y+2)):
 for xx in [(x-1)%W,x,(x+1)%W]:
  idx=yy*W+xx;f=F['flows'];e=F['polarmix'];p.append(dict(cell=idx,lat=float(d['lat'][yy]),lon=float(d['lon'][xx]),land_fraction=float(L[yy,xx]),old_land_temperature_C=float(F['tland'][yy,xx]),old_air_temperature_C=float(F['T'][yy,xx]),old_mean_height_m=float(d['h'][yy,xx]),directional_outgoing_fraction=f[:,yy,xx].tolist(),polar_outgoing_fraction=e[:,yy,xx].tolist(),dry_tracer_128_ratio=float(tr[yy,xx]),vapor_capacity_mm=float(F['qsat'][yy,xx])))
(P/'worst-cell-neighborhood.json').write_text(json.dumps(dict(worst_pre_condensation=m,pre_vapor_mass_equiv_hydrostatic_kPa=m['vapor_mm']*9.80665/1000,excess_mass_equiv_hydrostatic_kPa=m['excess_mm']*9.80665/1000,dry_column_mass_equiv_kPa=1500*9.80665/1000,actual_hydrostatic_pressure_not_solved=True,legacy_loss_max_fraction=.24,legacy_after_condensation_lower_bound_mm=m['vapor_mm']*(1-.24),neighborhood=p),indent=2))
