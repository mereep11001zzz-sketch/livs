import json, sys, hashlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]/'w119-sphere-face'; sys.path.insert(0,str(root))
from axial import *
out={}
def rel(v,w):return float(abs(v-w)/max(abs(v),abs(w),1))
def budgets(m,u):
 mass=u[:,0]; vv=u[:,1:4]/mass[:,None]; ke=.5*mass*dot(vv,vv); fe=C2*(mass*np.log(mass/M0)-mass+M0)
 return dict(zip(['KE','isothermal_free_energy_plus_KE','relative_A','absolute_A'],np.dot(m.area,np.stack([ke,ke+fe,R*np.cross(m.r,u[:,1:4])[:,2],R*np.cross(m.r,u[:,1:4])[:,2]+OMEGA*R**2*(1-m.r[:,2]**2)*mass],axis=1))))
for lev in (1,2,3,4):
 m=AxialMesh(lev);r=m.r;n=len(r);zero=np.zeros(n);zeros=np.zeros((n,3));q=.01+.005*r[:,0]
 rng=np.random.default_rng(49); vel=tangent(rng.normal(0,10,(n,3)),r)
 u=state(M0*(1+.02*r[:,0]),vel,q); x=m.encode(u); re=m.decode(x)
 d,o,t=m.flux(x,zero)
 # closed torque of constant area-pressure from exact great circle arm
 edge=m.arm*m.L
 csum=np.bincount(m.j,edge,n)-np.bincount(m.i,edge,n)
 # local pressure feedback sign, perturbation along x; expected tangent pressure acceleration downhill
 small=1e-5;u0=state(M0*(1+small*r[:,0]),zeros,q);x0=m.encode(u0,0);d0,_,_=m.flux(x0,zero,0)
 dp=d0[:,3,None]/m.coslat[:,None]*m.east+d0[:,1,None]*m.north
 gr=tangent(np.tile([1.,0.,0.],(n,1)),r); pr=dot(dp,gr)
 # asymmetric terrain with density correlated with dZ/dλ, analytic torque = -m g dz/dλ
 h=1000*r[:,0]+1000; mass=M0*(1+.1*r[:,1]);ut=state(mass,zeros,q);xt=m.encode(ut);dt,_,tt=m.flux(xt,h)
 analytic=float(np.dot(m.area,mass*G*1000*r[:,1]))
 calc=float(np.dot(m.area,dt[:,3])*R)
 eq=state(M0*np.exp(-G*h/C2),zeros,q);de,_,te=m.flux(m.encode(eq),h)
 out[str(lev)]={'area_rel':float(abs(m.area.sum()/(4*np.pi*R**2)-1)), 'min_coslat':float(m.coslat.min()),'encode_decode_momentum_abs_error':float(np.max(np.abs(re-u))),'torque_constant_cell_sum_rel_max':float(np.max(np.abs(csum)/m.perimeter)),'flat_axial_flux_relative_cancellation':float(abs(np.dot(m.area,d[:,3]))/np.dot(m.area,np.abs(d[:,3]))),'flat_mass_flux_relative_cancellation':float(abs(np.dot(m.area,d[:,0]))/np.dot(m.area,np.abs(d[:,0]))),'flat_tracer_flux_relative_cancellation':float(abs(np.dot(m.area,d[:,2]))/np.dot(m.area,np.abs(d[:,2]))),'pressure_wrong_direction_cells':int(np.sum(pr>1e-12)),'pressure_global_response_innerproduct':float(np.dot(m.area,pr)), 'asymmetric_terrain_analytic_torque':analytic,'asymmetric_terrain_discrete_torque':tt,'asymmetric_terrain_direct_axial_rhs_torque':calc,'asymmetric_torque_rel_error':rel(analytic,tt),'analytical_torque_same_sign':bool(analytic*tt>0),'asymmetric_torque_budget_rel_error':rel(calc,tt),'terrain_rest_rhs_abs_max':float(np.max(np.abs(de))),'terrain_rest_budget_torque':te,'max_outgoing_rate':float(o.max())}
# local pressure x perturbation evolves at both poles, and signed jet test
m=AxialMesh(2);r=m.r;n=len(r);zero=np.zeros(n);q=.01+.005*r[:,0]
rows=[]
for speed in (-20,20):
 v=speed*np.cross(np.tile([0,0,1],(n,1)),r)
 mass=M0*np.exp(-(speed**2+2*OMEGA*R*speed)*r[:,2]**2/(2*C2));u=state(mass,v,q)
 b,steps=m.evolve(u,zero,21600); a=budgets(m,u); f=budgets(m,b)
 rows.append({'speed':speed,'steps':steps,'velocity_RMS_error':float(m.rms(np.linalg.norm(b[:,1:4]/b[:,0,None]-v,axis=1))),'change':{k:float((f[k]-a[k])/a[k]) for k in a},'ledger':m.last_ledger})
out['signed_jet']=rows
m=AxialMesh(2);r=m.r;n=len(r);z=np.zeros(n);u=state(M0*(1+.001*r[:,0]),np.zeros_like(r),.01+.005*r[:,0]); sols=[]
for cfl in (.35,.175,.0875,.04375):
 w,steps=m.evolve(u,z,3600,cfl=cfl);sols.append((cfl,steps,w,m.last_ledger))
ref=sols[-1][2];out['time_refinement']=[{'cfl':c,'steps':s,'mass_rms_pa_error':float(m.rms((w[:,0]-ref[:,0])*G)),'velocity_rms_error':float(m.rms(np.linalg.norm(w[:,1:4]/w[:,0,None]-ref[:,1:4]/ref[:,0,None],axis=1))),'ledger':l} for c,s,w,l in sols[:-1]]
# Actual terrain torque evolution, not just instantaneous, nonzero axial budget.
r=m.r;h=1000*r[:,0]+1000;u=state(M0*(1+.1*r[:,1]),np.zeros_like(r),.01+.005*r[:,0]);b,s=m.evolve(u,h,360);L=m.last_ledger
out['terrain_actual_evolution']={'steps':s,'ledger':L,'axial_budget_relative_error':float(abs(L['absolute_axial_final']-L['absolute_axial_begin']-L['terrain_torque_integral_kg_m2_s'])/abs(L['absolute_axial_begin'])),'axial_change_nonzero':bool(abs(L['absolute_axial_final']-L['absolute_axial_begin'])>1e-8*abs(L['absolute_axial_begin']))}
out['source_hashes']={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in ('axial.py','sphere.py','run.py')}
print(json.dumps(out,indent=2))
