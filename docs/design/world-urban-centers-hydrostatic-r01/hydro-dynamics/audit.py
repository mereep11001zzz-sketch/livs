import json,hashlib,numpy as np
from pathlib import Path
from hydro import *
p=Path(__file__).parent;review=json.load(open(p/'hydro-review.json'));a=np.load(p/'hydro-arrays.npz')
m=HydroMesh(3);assert np.array_equal(m.r,a['r']);assert np.array_equal(m.area,a['area'])
out={}
for name,rot in [('thermal',0),('no_gravity',0),('stress',1)]:
 X=a[name+'_initial'];Y=a[name+'_final'];h0,v0,b0,P0,k0=m.fields(X,rot);h,v,b,P,k=m.fields(Y,rot)
 def integrate(x):return np.dot(m.area,x)
 e0=integrate(X[:,4]);e=integrate(Y[:,4]);A0=integrate(X[:,3])*R;A=integrate(Y[:,3])*R
 PE=integrate(P-P0);KE=integrate(k-k0)
 buoy0=integrate(RHO*h0*b0);buoy=integrate(RHO*h*b)
 out[name]={'mass_rel':float(abs(integrate(Y[:,0])-integrate(X[:,0]))/integrate(X[:,0])),'energy_rel':float(abs(e-e0)/e0),'AM_rel_scaled':float(abs(A-A0)/max(abs(A0),R*integrate(X[:,0])*300)),'KE_delta_J':float(KE),'PE_delta_J':float(PE),'energy_partition_relative_closure':float(abs(KE+PE-(e-e0))/e0),'weighted_buoyancy_integral_rel_change':float((buoy-buoy0)/buoy0),'depth_RMS_change_m':float(m.rms(h-h0)),'velocity_RMS_m_s':float(m.rms(np.linalg.norm(v,axis=1)))}
out['matched_control_initial_arrays_equal']=bool(np.array_equal(a['thermal_initial'],a['no_gravity_initial']))
out['same_density_buoyancy_response']=bool(out['thermal']['depth_RMS_change_m']>.01 and out['no_gravity']['depth_RMS_change_m']==0)
out['npz_sha_verified']=hashlib.sha256((p/'hydro-arrays.npz').read_bytes()).hexdigest()==review['sha256']
# local force sign and analytic pressure–depth equation at each mesh level, independent warm/cold.
out['local']=[]
for lev in (1,2,3,4):
 mm=HydroMesh(lev);r=mm.r;n=len(r);z=np.zeros_like(r);b0=B0*(1+.1*r[:,1]);x=mm.encode_h(np.full(n,H0),z,b0,0);d,_=mm.rhs_h(x,0);pe=d[:,3]/mm.coslat;acc=(pe[:,None]*mm.east+d[:,1,None]*mm.north)/x[:,0,None];grad=tangent(np.tile([0.,1.,0.],(n,1)),r);analytic=-.5*H0*B0*.1/R*grad
 out['local'].append({'level':lev,'physical_pressure_unit':'N/m integrated','downhill_wrong_cells':int((dot(acc,grad)>1e-12).sum()),'thermal_force_RMS_error_m_s2':float(mm.rms(np.linalg.norm(acc-analytic,axis=1))),'flat_pressure_force_expected_RMS_m_s2':float(mm.rms(np.linalg.norm(analytic,axis=1)))})
out['source_sha256']={f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['sphere.py','axial.py','hydro.py','run.py']}
(p/'independent-audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
