"""Conditional visible optical depth on warm rain candidate states.
No clipped radius: out-of-range cloud liquid mass remains separately reported."""
import numpy as np,json
from netCDF4 import Dataset
from rain_column import fixture
d=Dataset('reference/clouds-sw-bnd.nc');r=np.linspace(float(d['radliq_lwr'][:]),float(d['radliq_upr'][:]),len(d.dimensions['nsize_liq']))
lim=np.array(d['bnd_limits_wavenumber'][:]);b=int(np.where((lim.min(axis=1)<=1e4/.55)&(lim.max(axis=1)>=1e4/.55))[0][0]);ext=np.array(d['extliq'][b],float)
p=np.load('rain-profiles.npz');out=[]
for case in ['cloud_dry','cloud_humid','supersat']:
 a=p[case+'-40-5'];f=fixture(40,case);rho=f['rho'];dz=f['dz']
 for j,frame in enumerate(a):
  qc=frame[1];lwp=np.maximum(0,qc*rho*dz*1000);radius=np.cbrt(3*qc*rho/(4*np.pi*1000*70e6))*1e6
  mask=(radius>=r[0])&(radius<=r[-1])&(lwp>0)
  invalid=float(np.sum(lwp[~mask]));tau=float(np.sum(np.interp(radius[mask],r,ext)*lwp[mask]))
  out.append({'case':case,'seconds':60*j,'LWP_gm2':float(lwp.sum()),'valid_LWP_gm2':float(lwp[mask].sum()),'invalid_LWP_gm2':invalid,'valid_partial_tau':tau,'complete':invalid<1e-6})
json.dump(out,open('cloud-column-optics.json','w'),indent=2)
for c in ['cloud_dry','cloud_humid','supersat']:
 z=[x for x in out if x['case']==c];print(c,'first',z[0],'max tau',max(x['valid_partial_tau'] for x in z),'not complete',sum(not x['complete'] for x in z))
