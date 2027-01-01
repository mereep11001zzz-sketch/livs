"""Independent RRTMGP liquid cloud optical property table comparison.
No actual radiative transfer solve in this R09 lane; SW extinction only."""
import json,numpy as np
from netCDF4 import Dataset
d=Dataset('reference/clouds-sw-bnd.nc')
r=np.linspace(float(d['radliq_lwr'][:]),float(d['radliq_upr'][:]),len(d.dimensions['nsize_liq']))
limits=np.array(d['bnd_limits_wavenumber'][:]);visible=1e4/.55
b=int(np.where((limits.min(axis=1)<=visible)&(limits.max(axis=1)>=visible))[0][0])
ext=np.array(d['extliq'][b],dtype=float);ssa=np.array(d['ssaliq'][b],dtype=float);asy=np.array(d['asyliq'][b],dtype=float)
rows=[]
# Physics: monodisperse diagnostic radius from number and liquid volume.
for N in [50.,70.,100.,200.]:
 for lwc in [.1,.3,.7,1.5]: # g per m3
  radius=(3*lwc/1000/(4*np.pi*1000*N*1e6))**(1/3)*1e6
  for dz in [100.,300.,700.]:
   lwp=lwc*dz;valid=r[0]<=radius<=r[-1]
   geom=3/(2*1000*radius*1e-6)/1000
   rr={'N_cm3':N,'LWC_g_m3':lwc,'thickness_m':dz,'LWP_gm2':lwp,'effective_radius_um_monodisperse':radius,'geometric_extinction_m2_g':geom,'geometric_tau':geom*lwp,'in_table':bool(valid)}
   if valid:
    e=float(np.interp(radius,r,ext));rr.update({'table_extinction_m2_g':e,'table_tau':e*lwp,'table_ssa':float(np.interp(radius,r,ssa)),'table_asymmetry':float(np.interp(radius,r,asy)),'geometric_relative_error':(geom-e)/e})
   rows.append(rr)
out={'bands_cm_inv':limits.tolist(),'visible_band_index':b,'visible_wavenumbers_cm_inv':limits[b].tolist(),'radii_um':r.tolist(),'rows':rows,'scope':'Mie/RRTMGP tabulated liquid extinction vs geometric-optics approximation, not all-sky radiation or droplet microphysics.'}
open('cloud-optics-results.json','w').write(json.dumps(out,indent=2)+'\n')
print('cases',len(rows),'in range',sum(v['in_table'] for v in rows),'maximum geometric difference',max(abs(x['geometric_relative_error']) for x in rows if x['in_table']))
for x in rows:
 if x['LWC_g_m3']==.3 and x['thickness_m']==300:print(x)
