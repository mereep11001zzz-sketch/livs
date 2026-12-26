import json,hashlib,numpy as np
from pathlib import Path
base=Path(__file__).resolve().parents[1]
p=base/'w120-coupling-bridge';j=json.load(open(p/'bridge-review.json'));a=np.load(p/'bridge-arrays.npz')
area=a['area'];tol=1e-10
rows={}
for stage in ('initial','horizontal','final'):
 s=a['sphere_'+stage];t=a['thermal_'+stage]
 # thermal N×2×4 top→bottom; sphere 2×N×4 bottom→top
 tmatch=t.transpose(1,0,2)[::-1,:,:2];smatch=s[:,:,[0,2]]
 tm=np.einsum('n,nkf->f',area,t)
 sm=np.einsum('n,knf->f',area,s)
 rows[stage]={'layer_mass_rel_max':float(np.max(np.abs(tmatch[:,:,0]-smatch[:,:,0])/np.maximum(1,np.abs(smatch[:,:,0])))),'layer_water_rel_max':float(np.max(np.abs(tmatch[:,:,1]-smatch[:,:,1])/np.maximum(1,np.abs(smatch[:,:,1])))),'thermal_global_mass_water_tracer_energy':tm.tolist(),'sphere_global_encoded_mass_meridional_water_A_over_R':sm.tolist(),'all_positive_mass':bool(np.all(t[:,:,0]>0) and np.all(s[:,:,0]>0)),'thermal_vapor_fraction_range':[float(np.min(t[:,:,1]/t[:,:,0])),float(np.max(t[:,:,1]/t[:,:,0]))]}
init=np.array(rows['initial']['thermal_global_mass_water_tracer_energy'])
for s in rows.values():s['thermal_global_relative_change']=((np.array(s['thermal_global_mass_water_tracer_energy'])-init)/np.maximum(1,np.abs(init))).tolist()
# reconstruct horizontal change directly from stored paired extensive flux
ext=a['face_extensive'];i=a['face_i'];jj=a['face_j'];t0=a['thermal_initial'];pred=t0.copy()
for k in range(2):
 tk=1-k
 for e,(ii,ji) in enumerate(zip(i,jj)):
  pred[ii,tk]-=ext[k,e]/area[ii];pred[ji,tk]+=ext[k,e]/area[ji]
actual=a['thermal_horizontal']
# layer mass flux changes with exact sphere area and stored dt*L*fm; expected energy from same ext.
flux_err_fields=np.max(np.abs(pred-actual)/np.maximum(1,np.abs(actual)),axis=(0,1)); interface_work=actual[:,:,3]-pred[:,:,3]; work_sum_rel=float(np.max(np.abs(interface_work.sum(1))/np.maximum(1,np.abs(actual[:,:,3]).sum(1))))
# isolated vertical move leaves each column aggregate of thermal fields and sphere encoded state.
vertical_rel=float(np.max(np.abs(a['thermal_final'].sum(1)-a['thermal_horizontal'].sum(1))/np.maximum(1,np.abs(a['thermal_horizontal']).sum(1))))
svrel=float(np.max(np.abs(a['sphere_final'].sum(0)-a['sphere_horizontal'].sum(0))/np.maximum(1,np.abs(a['sphere_horizontal']).sum(0))))
out={'source_sha256':{str(q.relative_to(base)):hashlib.sha256(q.read_bytes()).hexdigest() for q in [p/'bridge.py',base/'w120-sphere/layered.py',base/'w120-thermo-coupling/coupling.py',base/'w120-thermo-coupling/thermo119.py']},'npz_sha_verified':hashlib.sha256((p/'bridge-arrays.npz').read_bytes()).hexdigest()==j['array_sha256'],'stage_budgets':rows,'direct_face_flux_reconstruction_mass_water_tracer_energy_rel':flux_err_fields.tolist(),'horizontal_thermal_interface_work_exchange_J_m2_peak':float(np.abs(interface_work).max()),'horizontal_thermal_interface_work_column_residual_rel':work_sum_rel,'vertical_column_thermal_extensive_conservation_rel':vertical_rel,'vertical_column_sphere_encoded_conservation_rel':svrel,'face_flux_count':int(np.count_nonzero(a['face_mass_flux'])),'scope':'one Euler horizontal stage 45s; top→bottom thermal reversed to bottom→top sphere. gravity overridden in bridge to sphere G; finite rigid lid top pressure vs zero diagnostic sphere top, pressure/temperature never feeds back; KE loss not returned to heat. Numerical contract only, no full coupled primitive equations, no climate adoption.','original_review':j}
(Path(__file__).parent/'bridge-audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
