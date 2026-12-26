import json,sys,hashlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]/'w120-sphere';sys.path.insert(0,str(root))
from layered import *
report={}
def layerbud(mesh,X):
 return np.stack([np.dot(mesh.area,x) for x in X])*np.array([1,1,1,mesh.radius])
def momvel(u):return u[:,:,1:4]/u[:,:,0,None]
for lev in (1,2,3,4):
 m=LayerMesh(lev);r=m.r;n=len(r);M=M0*(1+.02*r[:,0]);q=.01+.004*r[:,1]
 v=18*np.cross(np.tile([0,0,1.],(n,1)),r);u=state(M,v,q); frac=.65
 X=m.encode_layers(np.stack([frac*u,(1-frac)*u]));d,o,t=m.hflux(X,np.zeros(n))
 ref,ro,rt=m.flux(m.encode(u),np.zeros(n));e=float(np.max(np.abs(d.sum(0)-ref)/np.maximum(1,np.abs(ref))))
 # Separate vertical transfer: x-skewed mass & q, local equality and shear energy.
 f=.65+.3*r[:,2];U=np.stack([state(f*M,v,q),state((1-f)*M,-.7*v,2*q)])
 X=m.encode_layers(U);Y,info=m.vertical(X,540,240,360);W=m.decode_layers(Y)
 expected=.65+(f-.65)*np.exp(-540/360)
 oldm=U[:,:,0];newm=W[:,:,0]; p0=np.sum(oldm[:,:,None]*momvel(U),axis=0);p1=np.sum(newm[:,:,None]*momvel(W),axis=0)
 sh0=np.linalg.norm(momvel(U)[0]-momvel(U)[1],axis=1);sh1=np.linalg.norm(momvel(W)[0]-momvel(W)[1],axis=1)
 # Exact mass and momentum relaxation donor formula then symmetric mix; verify each local layer.
 amt=(X[0,:,0]-.65*X[:,:,0].sum(0))*(1-np.exp(-540/360))
 d0=-np.maximum(amt,0)[:,None]*X[0]/X[0,:,0,None]+np.maximum(-amt,0)[:,None]*X[1]/X[1,:,0,None]
 Z=X.copy();Z[0]+=d0;Z[1]-=d0
 tr=Z[0,:,0]*Z[1,:,0]/Z[:,:,0].sum(0)*(1-np.exp(-540/240))
 dv=tr[:,None]*(Z[1]/Z[1,:,0,None]-Z[0]/Z[0,:,0,None]);Z[0]+=dv;Z[1]-=dv
 ledger0=layerbud(m,X);ledger1=layerbud(m,Y)
 # nonuniform fractions and flat total, signed layer horizontal pressure-exchange ledger
 X_=m.encode_layers(U);dh,oo,tt=m.hflux(X_,np.zeros(n));bb=layerbud(m,dh)
 report[str(lev)]={'same_layer_reduction_rhs_rel':e,'same_layer_torque_sum_rel':float(abs(t.sum()-rt)/max(1,abs(np.dot(m.area,np.abs(ref[:,3]))*R))),'vertical_fraction_max_abs_err':float(np.max(np.abs(newm[0]/newm.sum(0)-expected))),'vertical_local_conserved_state_rel':info['column_residual'],'vertical_local_cartesian_momentum_rel':float(np.max(np.abs(p1-p0)/np.maximum(1,np.sum(np.abs(U[:,:,1:4]),axis=0)))),'vertical_formula_rel_error':float(np.max(np.abs(Y-Z)/np.maximum(1,np.abs(Z)))),'vertical_K_removed_J':info['kinetic_removed_J'],'vertical_analytical_ke_residual':info['ke_check_rel'],'vertical_analytic_transfer_ledger_rel':float(np.max(np.abs(np.array(info['transfer_into_layer0'])-(ledger1-ledger0)[0])/np.maximum(1,np.abs(ledger0[0])))),'vertical_local_shear_never_increased':bool(np.all(sh1<=sh0+1e-10)),'vertical_water_layer_budget_change':(ledger1-ledger0)[:,2].tolist(),'vertical_mass_layer_budget_change':(ledger1-ledger0)[:,0].tolist(),'flat_layer_torque_RHS':bb[:,3].tolist(),'flat_layer_torque_reported':tt.tolist(),'flat_global_torque_relative_abs':float(abs(bb[:,3].sum())/max(1,np.sum(np.abs(bb[:,3]))))}
# independent stage-by-stage run with layer ledger from actual production methods; no source changes.
m=LayerMesh(2);r=m.r;n=len(r);z=4000*np.maximum(0,r[:,0])**2;mass=M0*np.exp(-G*z/C2)*np.where(r[:,2]>0,1.5,.5);frac=.80+.15*r[:,1]
v=tangent(np.tile([90.,-30.,50.],(n,1)),r);q=(r[:,0]>0).astype(float)
u=np.stack([state(frac*mass,v,q),state((1-frac)*mass,-.6*v,1-q)])
X=m.encode_layers(u);b0=layerbud(m,X);ledgerV=np.zeros((2,4));ledgerH=np.zeros((2,4));ke=0.;res=0.;elapsed=0.;steps=0;positive=True;stage_max=0
duration=600.;retry=0
while elapsed<duration:
 vv=m.decode_layers(X);speed=np.linalg.norm(vv[:,:,1:4],axis=2)/vv[:,:,0]
 dt=min(duration-elapsed,.35*np.min(m.area/m.perimeter)/(speed.max()+C))
 while True:
  A,k1=m.vertical(X,dt/2,240,360);d,o,t=m.hflux(A,z);B=A+dt*d
  if dt*o.max()>.9 or not m.layers_positive(B):dt*=.5;retry+=1;continue
  db,ob,tb=m.hflux(B,z);Cc=.5*(A+B+dt*db)
  if dt*ob.max()>.9 or not m.layers_positive(Cc):dt*=.5;retry+=1;continue
  E,k2=m.vertical(Cc,dt/2,240,360);break
 ledgerV+=layerbud(m,A-X)+layerbud(m,E-Cc);ledgerH+=.5*dt*(layerbud(m,d)+layerbud(m,db))
 ke+=k1['kinetic_removed_J']+k2['kinetic_removed_J'];res=max(res,k1['column_residual'],k2['column_residual']);stage_max=max(stage_max,float(dt*max(o.max(),ob.max())))
 positive &= all(m.layers_positive(s) for s in (A,B,Cc,E));X=E;elapsed+=dt;steps+=1
bf=layerbud(m,X);end=m.decode_layers(X);rel=(bf-b0-ledgerV-ledgerH)/np.maximum(1,np.maximum(np.abs(b0),np.abs(bf)))
direct=m.evolve2(u,z,duration,240,360); ledgerprod=m.last; directerr=float(np.max(np.abs(direct-end)/np.maximum(1,np.abs(end))))
report['coupled_independent_layer_ledger']={'steps':steps,'rejected':retry,'max_donor_fraction_any_stage':stage_max,'all_stages_positive':bool(positive),'layer_initial_mass':b0[:,0].tolist(),'layer_initial_water':b0[:,2].tolist(),'layer_initial_absolute_axial':b0[:,3].tolist(),'layer_vertical_mass_water_axial_delta':ledgerV[:,[0,2,3]].tolist(),'layer_horizontal_mass_water_axial_delta':ledgerH[:,[0,2,3]].tolist(),'layer_budget_relative_closure_mass_water_axial':rel[:,[0,2,3]].tolist(),'vertical_column_residual':res,'kinetic_energy_removed_J':ke,'q_final_range':[float((end[:,:,4]/end[:,:,0]).min()),float((end[:,:,4]/end[:,:,0]).max())],'min_mass':float(end[:,:,0].min()),'actual_evolve_match_rel':directerr,'production_vertical_transfer_ledger_match_rel':(np.abs(np.array(ledgerprod['vertical_transfer_into_layer0'])-ledgerV[0])/np.maximum(1,np.abs(b0[0]))).tolist(),'production_ke_removed_ledger_match_rel':float(abs(ledgerprod['vertical_kinetic_removed_J']-ke)/max(1,ke)),'production_max_kinetic_ledger_rel_residual':ledgerprod['max_kinetic_ledger_rel_residual'],'whole_column_mass_water_axial_relative_closure':((bf.sum(0)-b0.sum(0)-ledgerH.sum(0)-ledgerV.sum(0))/np.maximum(1,np.abs(b0).sum(0)))[[0,2,3]].tolist(),'vertical_whole_mass_water_axial_delta':ledgerV.sum(0)[[0,2,3]].tolist(),'vertical_whole_mass_water_axial_rel':(ledgerV.sum(0)/np.maximum(1,np.abs(b0).sum(0)))[[0,2,3]].tolist()}
# fixed physical time refinement under full two-layer exchange
m=LayerMesh(2);r=m.r;n=len(r);z=np.zeros(n);mass=M0*(1+.003*r[:,0]);f=.65+.04*r[:,1];v=8*np.cross(np.tile([0,0,1.],(n,1)),r);u=np.stack([state(f*mass,v,np.full(n,.01)),state((1-f)*mass,-v,np.full(n,.02))])
sol=[]
for c in (.35,.175,.0875,.04375):
 u1=m.evolve2(u,z,900,1200,2400,cfl=c);sol.append((c,m.last['steps'],u1))
ref=sol[-1][2];report['coupled_time_refinement']=[{'cfl':c,'steps':s,'layer_mass_rms_error_Pa':float(np.sqrt(np.mean([m.rms((v[k,:,0]-ref[k,:,0])*G)**2 for k in (0,1)]))),'layer_velocity_rms_error_m_s':float(np.sqrt(np.mean([m.rms(np.linalg.norm(momvel(v)[k]-momvel(ref)[k],axis=1))**2 for k in (0,1)])))} for c,s,v in sol[:-1]]
report['source_hashes']={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in ('layered.py','axial.py','sphere.py')}
print(json.dumps(report,indent=2))
