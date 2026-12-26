import json,sys,hashlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]/'w121-sphere';sys.path.insert(0,str(root))
from energy import *
report={}
def state2(msh,m,v,q,T,rot=1):return np.stack([msh.encode_energy(m[k],v[k],q[k],T[k],rot) for k in (0,1)])
def fields(msh,X,rot=1):
 rows=[msh.decode_energy(x,rot) for x in X]
 return np.array([r[1] for r in rows]),np.array([r[2] for r in rows]),np.array([r[3] for r in rows]),np.array([r[4] for r in rows])
def flux_rel(msh,d):
 b=np.dot(msh.area,d);den=np.dot(msh.area,np.abs(d));return (np.abs(b)/np.maximum(1,den)).tolist()
for lev in (1,2,3,4):
 m=EnergyMesh(lev);r=m.r;n=len(r);rng=np.random.default_rng(123);q=.01+.005*r[:,1];M=M0*(1+.02*r[:,2]);v=tangent(rng.normal(0,10,(n,3)),r);T=285+5*r[:,0]
 x=m.encode_energy(M,v,q,T);d,o=m.hflux(x)
 # Independent east-west thermal pressure gradient, constant density and zero v, rotation active.
 u=m.encode_energy(np.full(n,M0),np.zeros_like(r),q,T);du,_=m.hflux(u)
 pe=(du[:,3]-m.planetary*du[:,0])/m.coslat
 acc=(pe[:,None]*m.east+du[:,1,None]*m.north)/u[:,0,None]
 grad=tangent(np.tile([1.,0,0],(n,1)),r);proj=dot(acc,grad)
 # matched cold sign swap
 uc=m.encode_energy(np.full(n,M0),np.zeros_like(r),q,285-5*r[:,0]);dc,_=m.hflux(uc)
 pec=(dc[:,3]-m.planetary*dc[:,0])/m.coslat
 accc=(pec[:,None]*m.east+dc[:,1,None]*m.north)/uc[:,0,None]
 # isolated nonuniform shear/temperature/tracer with nonuniform layer mass
 f=.65+.2*r[:,2];v2=-.7*v
 X=state2(m,np.stack([f*M,(1-f)*M]),np.stack([v,v2]),np.stack([q,2*q]),np.stack([T,T-10]))
 Y,heat=m.mixing(X,720,480);v0,T0,k0,p0=fields(m,X);v1,T1,k1,p1=fields(m,Y)
 locheat=(k0-k1).sum(0);internal_gain=((Y[:,:,4]-k1)-(X[:,:,4]-k0)).sum(0)
 locheat_expected=.5*X[0,:,0]*X[1,:,0]/X[:,:,0].sum(0)*(1-np.exp(-2*720/480))*dot(v0[0]-v0[1],v0[0]-v0[1])
 scaled=np.maximum(1,np.abs(X).sum(0))
 # exact identical state mixing (equal composition and velocity/T, proportional masses).
 eq=np.stack([.65*x,.35*x]);eqm,eqheat=m.mixing(eq,600,240)
 # Hflux pressure EOS check, local pressure acceleration signs.
 U,vs,Ts,ke,ps=m.decode_energy(x)
 report[str(lev)]={'closed_horizontal_mass_water_A_energy_relative_flux_sum':[flux_rel(m,d)[i] for i in (0,2,3,4)],'EOS_pressure_rel_error':float(np.max(np.abs(ps-RD*M*T)/np.maximum(1,RD*M*T))),'warm_gradient_wrong_sign_cells':int(np.sum(proj>1e-12)),'cold_gradient_wrong_sign_cells':int(np.sum(dot(accc,grad)<-1e-12)),'warm_gradient_acceleration_RMS':float(m.rms(np.linalg.norm(acc,axis=1))),'vertical_column_extensive_residual':float(np.max(np.abs(Y.sum(0)-X.sum(0))/scaled)),'vertical_analytic_heat_vs_local_kinetic_change_rel':float(np.max(np.abs(locheat-locheat_expected)/np.maximum(1,np.abs(k0).sum(0)))),'vertical_analytic_heat_vs_local_internal_gain_scaled':float(np.max(np.abs(internal_gain-locheat_expected)/np.maximum(1,np.abs(X[:,:,4]).sum(0)))),'vertical_global_analytic_heat_match_rel':float(abs(heat-np.dot(m.area,locheat_expected))/heat),'vertical_shear_ratio_max_err':float(np.max(np.abs(np.linalg.norm(v1[0]-v1[1],axis=1)-np.linalg.norm(v0[0]-v0[1],axis=1)*np.exp(-720/480)))),'identical_layer_mix_rel_state_change':float(np.max(np.abs(eqm-eq)/np.maximum(1,np.abs(eq)))),'identical_layer_heat_J':eqheat}
# externally forced spatially uniform rest; exact layer T response without mixing, and global E ledger.
m=EnergyMesh(2);r=m.r;n=len(r);M=np.full(n,M0);masses=np.stack([.65*M,.35*M]);q=np.stack([np.zeros(n),np.ones(n)]);vv=np.zeros((2,n,3));T=np.stack([np.full(n,280.),np.full(n,300.)]);A=state2(m,masses,vv,q,T)
H=np.stack([np.full(n,12.),np.full(n,-3.)]);duration=600.;B=m.evolve(A,duration,np.inf,rot=1,heat=H)
v1,T1,k,p=fields(m,B);expT=T+H*duration/(CV*masses);t0=m.total(A);t1=m.total(B);expected=t0.copy();expected[4]+=np.sum(H*m.area[None])*duration
report['external_heat_uniform_exact']={'max_temperature_abs_error_K':float(np.max(np.abs(T1-expT))),'max_velocity_m_s':float(np.linalg.norm(v1,axis=2).max()),'mass_water_axial_energy_relative_ledger_error':((t1-expected)/np.maximum(1,np.abs(expected)))[[0,2,3,4]].tolist(),'actual_heat_J':m.last['external_heat_J'],'expected_heat_J':float(np.sum(H*m.area[None])*duration),'q_bounds':[float((B[:,:,2]/B[:,:,0]).min()),float((B[:,:,2]/B[:,:,0]).max())]}
# stronger coupled stress, sharp tracer and unequal layers, varying pressure, velocity and T.
r=m.r;f=.65+.2*r[:,0];mass=M0*(1+.2*r[:,2]);q=np.stack([(r[:,1]>0).astype(float),(r[:,1]<0).astype(float)]);v=tangent(np.tile([80.,-30.,50.],(n,1)),r)
A=state2(m,np.stack([f*mass,(1-f)*mass]),np.stack([v,-.6*v]),q,np.stack([280+35*r[:,0],300-40*r[:,0]]));dur=1200.;H=np.stack([10+2*r[:,1],-2+3*r[:,1]])
B=m.evolve(A,dur,480,rot=1,heat=H);v1,T1,k,p=fields(m,B);aa=m.total(A);bb=m.total(B);ee=aa.copy();ee[4]+=m.last['external_heat_J']
report['coupled_stress']={'steps':m.last['steps'],'rejected':m.last['rejected'],'min_mass':float(B[:,:,0].min()),'min_T_K':float(T1.min()),'min_pressure':float(p.min()),'q_range':[float((B[:,:,2]/B[:,:,0]).min()),float((B[:,:,2]/B[:,:,0]).max())],'mass_water_axial_energy_relative_ledger_error':((bb-ee)/np.maximum(1,np.abs(ee)))[[0,2,3,4]].tolist(),'vertical_heat_J':m.last['vertical_kinetic_to_internal_expected_J']}
# actual time refinement independent of mesh: same nonuniform temperature velocity shear, short evolution.
sol=[]
for cfl in (.25,.125,.0625,.03125):
 B=m.evolve(A,600,480,rot=1,heat=H,cfl=cfl);sol.append((cfl,m.last['steps'],B))
ref=sol[-1][2];vr,Tr,_,_=fields(m,ref)
report['time_refinement']=[]
for c,s,B in sol[:-1]:
 v,T,_,_=fields(m,B);report['time_refinement'].append({'cfl':c,'steps':s,'mass_rms':float(np.sqrt(np.mean([m.rms(B[k,:,0]-ref[k,:,0])**2 for k in (0,1)]))),'velocity_rms':float(np.sqrt(np.mean([m.rms(np.linalg.norm(v[k]-vr[k],axis=1))**2 for k in (0,1)]))),'temperature_rms':float(np.sqrt(np.mean([m.rms(T[k]-Tr[k])**2 for k in (0,1)])))})
report['source_hashes']={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in ('energy.py','axial.py','sphere.py','run.py')}
print(json.dumps(report,indent=2))
