import json,hashlib,numpy as np
from pathlib import Path
from atmosphere import *
p=Path(__file__).parent;m=AtmosMesh(2);a=np.load(p/'atmos-arrays.npz');j=json.load(open(p/'atmos-review.json'));assert np.array_equal(m.r,a['r']) and np.array_equal(m.area,a['area'])
out={}
for key in ['stable_rest','unstable','unstable_no_vertical','unstable_no_gravity','coupled_thermal']:
 A=a[key+'_initial'];B=a[key+'_final'];g=0 if key.endswith('no_gravity') else G0;ledger=j['results'][key];rot=1
 def read(X):
  U,v,T,ke,P=m.field(X,rot,g);pe=g*Z[:,None]*X[:,:,0];internal=CV*X[:,:,0]*T
  return np.stack([np.dot(X[:,:,0],m.area),np.dot(X[:,:,2],m.area),np.dot(X[:,:,0]-X[:,:,2],m.area),R*np.dot(X[:,:,3],m.area),np.dot(X[:,:,4],m.area),np.dot(pe,m.area),np.dot(ke,m.area),np.dot(internal,m.area)],axis=1)
 x=read(A);y=read(B);du=np.array(ledger['vertical_upward_extensive'])[[0,2,3,4]];delta=y-x;idx=[0,1,3,4];expected=np.stack([-du,du])
 # read actual energy partition equality, not merely state encoding.
 out[key]={'mass_water_dry_AM_totalE_PE_KE_internal_initial_by_layer':x.tolist(),'mass_water_dry_AM_totalE_PE_KE_internal_final_by_layer':y.tolist(),'total_closed_LEDGER_relative':(delta.sum(0)/np.maximum(1,np.abs(x).sum(0)))[:5].tolist(),'per_layer_vertical_mass_water_AM_E_rel':((delta[:,idx]-expected)/np.maximum(1,np.abs(x[:,idx]))).tolist(),'energy_partition_delta_J':delta.sum(0)[5:].tolist(),'energy_partition_relative_closure':float(abs(delta.sum(0)[4]-delta.sum(0)[5:].sum())/x[:,4].sum())}
out['arrays_sha_verified']=hashlib.sha256((p/'atmos-arrays.npz').read_bytes()).hexdigest()==j['sha256'];out['no_exchange_identical_initial']=bool(np.array_equal(a['unstable_initial'],a['unstable_no_vertical_initial']))
# No-G same primitive M,T,v,q, not same total E (gravitational potential excluded).
A=a['unstable_initial'];B=a['unstable_no_gravity_initial'];u,v,T,k,P=m.field(A,1,G0);u0,v0,T0,k0,P0=m.field(B,1,0)
out['no_g_primitive_state_match']={'M_q_v_relative_max':float(np.max(np.abs(u-u0)/np.maximum(1,np.abs(u)))),'T_abs_max_K':float(np.max(np.abs(T-T0))),'total_E_difference_matches_gzM_relative':float(np.max(np.abs(A[:,:,4]-B[:,:,4]-G0*Z[:,None]*A[:,:,0])/A[:,:,4]))}
# Pressure imbalance isolated, convective transfer disabled. Positive lower overpressure => up transfer, residual decreases.
n=len(m.r);T=np.full((2,n),285.);M=m.ref_mass(T,np.full(n,2000.));M[0]*=1.09;M[1]*=.91;A=m.encode_column(M,np.zeros((2,n,3)),np.full((2,n),.01),T)
pf0,_,_=m.pressure_interface(A,1,G0);B,l=m.vertical(A,600,1,G0,1800,np.inf);pf,_,_=m.pressure_interface(B,1,G0)
out['isolated_pressure_relaxation']={'initial_interface_mismatch_Pa':float(m.rms(pf0[0]-pf0[1])),'final_interface_mismatch_Pa':float(m.rms(pf[0]-pf[1])),'upward_mass_kg':l['upward_pressure_mass'],'downward_mass_kg':l['downward_pressure_mass'],'convective_mass_kg':l['symmetric_convective_mass'],'column_residual':l['column_residual'],'positive':m.valid_col(B,1,G0)}
# Dry stability criterion plus pressure response at finer/coarser time on same mesh, coupled state.
A=a['coupled_thermal_initial'];sol=[]
for cfl in (.25,.125,.0625,.03125):
 Y,l=m.evolve_col(A,1200,cfl=cfl);sol.append((cfl,l['steps'],Y))
U0,v0,T0,k0,P0=m.field(sol[-1][2],1,G0);out['time_refinement']=[]
for c,s,Y in sol[:-1]:
 U,v,T,k,P=m.field(Y,1,G0)
 out['time_refinement'].append({'cfl':c,'steps':s,'mass_RMS':float(np.sqrt(np.mean([m.rms(U[k,:,0]-U0[k,:,0])**2 for k in (0,1)]))),'temperature_RMS_K':float(np.sqrt(np.mean([m.rms(T[k]-T0[k])**2 for k in (0,1)]))),'velocity_RMS_m_s':float(np.sqrt(np.mean([m.rms(np.linalg.norm(v[k]-v0[k],axis=1))**2 for k in (0,1)])))})
out['source_sha256']={f:hashlib.sha256((p/f).read_bytes()).hexdigest() for f in ['sphere.py','axial.py','energy.py','atmosphere.py','run.py']}
(p/'independent-audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in j['results']},indent=2))
