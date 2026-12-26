import json,hashlib,numpy as np
from atmosphere import *
checks={};rows={};arrays={}
def ck(n,c,v):checks[n]={'pass':bool(c),'metric':v}
def diag(m,A,B,ledger,rot,g):
 a=m.budget_layer(A);b=m.budget_layer(B);du=np.array(ledger['vertical_upward_extensive']);expected=np.stack([-du,du]);err=(b-a-expected)/np.maximum(1,np.abs(a));ix=[0,2,3,4]
 U,v,T,ke,P=m.field(B,rot,g);U0,v0,T0,ke0,P0=m.field(A,rot,g)
 pe=lambda X:float(np.dot(m.area,g*(Z[:,None]*X[:,:,0]).sum(0)))
 globalerr=(b.sum(0)-a.sum(0))/np.maximum(1,np.abs(a).sum(0));pf,T,P=m.pressure_interface(B,rot,g);pf0,T0,P0=m.pressure_interface(A,rot,g)
 out={'layer_mass_water_AM_E_rel_error':err[:,ix].tolist(),'global_mass_water_AM_E_rel_error':globalerr[ix].tolist(),'min_mass':float(B[:,:,0].min()),'min_T_K':float(T.min()),'min_pressure_Pa':float(P.min()/DZ),'max_speed_m_s':float(np.linalg.norm(v,axis=2).max()),'q_range':[float((B[:,:,2]/B[:,:,0]).min()),float((B[:,:,2]/B[:,:,0]).max())],'initial_superadiabatic_K':float(m.rms(np.maximum(0,T0[0]-T0[1]-g*DZ/CP))),'final_superadiabatic_K':float(m.rms(np.maximum(0,T[0]-T[1]-g*DZ/CP))),'initial_interface_pressure_mismatch_RMS_Pa':float(m.rms(pf0[0]-pf0[1])),'final_interface_pressure_mismatch_RMS_Pa':float(m.rms(pf[0]-pf[1])),'PE_change_J':pe(B)-pe(A),'KE_change_J':float(np.dot(m.area,(ke-ke0).sum(0))),'internal_change_J':float(np.dot(m.area,(CV*B[:,:,0]*T-CV*A[:,:,0]*T0).sum(0))),**ledger}
 return out
def run(m,name,A,duration,rot=1,g=G0,tp=1800.,tm=900.):
 B,l=m.evolve_col(A,duration,rot,g,tp,tm);out=diag(m,A,B,l,rot,g);rows[name]=out;arrays[name+'_initial']=A;arrays[name+'_final']=B
 ck(name+' global M/Q/A/E',np.max(np.abs(out['global_mass_water_AM_E_rel_error']))<1e-12,out['global_mass_water_AM_E_rel_error'])
 ck(name+' layer M/Q/A/E transfer',np.max(np.abs(out['layer_mass_water_AM_E_rel_error']))<1e-11,out['layer_mass_water_AM_E_rel_error'])
 ck(name+' positive',m.valid_col(B,rot,g),[out['min_mass'],out['min_T_K'],out['min_pressure_Pa']]);return B,out
m=AtmosMesh(2);r=m.r;n=len(r);zero=np.zeros((2,n,3));q=np.full((2,n),.01);total=np.full(n,2000.)
# hydrostatically matched stable rest. Same surface columns, zero motion; dry static energy increases aloft.
T=np.full((2,n),285.);M=m.ref_mass(T,total);A=m.encode_column(M,zero,q,T);B,s=run(m,'stable_rest',A,7200)
ck('stable no spontaneous flow',s['max_speed_m_s']<1e-8 and s['symmetric_convective_mass']==0 and np.max(np.abs(B-A)/np.maximum(1,np.abs(A)))<1e-8,s)
# superadiabatic dry static energy: pressure initially matched; instability exchange and subsequent pressure readjust.
T=np.stack([np.full(n,305.),np.full(n,280.)]);M=m.ref_mass(T,total);A=m.encode_column(M,zero,q,T)
B,u=run(m,'unstable',A,7200);ck('unstable convection active and reduces lapse',u['symmetric_convective_mass']>0 and u['final_superadiabatic_K']<u['initial_superadiabatic_K'],u)
C,off=run(m,'unstable_no_vertical',A,7200,tp=np.inf,tm=np.inf);ck('no vertical control preserves unstable',off['symmetric_convective_mass']==0 and abs(off['final_superadiabatic_K']-off['initial_superadiabatic_K'])<1e-9,off)
ck('same initial no-exchange',np.array_equal(arrays['unstable_initial'],arrays['unstable_no_vertical_initial']),True)
# matched gravity-removal comparison: same M,T,v,Q, re-encode E with omitted PE. No-G is a different force law.
A0=m.encode_column(M,zero,q,T,g=0.);D,ng=run(m,'unstable_no_gravity',A0,7200,g=0.);ck('no-G changes vertical physical response',abs(ng['symmetric_convective_mass']-u['symmetric_convective_mass'])>1e10,ng['symmetric_convective_mass'])
# actual horizontally varying warm anomaly, pressure gradient generates flow. Nontrivial tracer and shear.
T=np.stack([295+10*r[:,0],282-6*r[:,0]]);M=m.ref_mass(T,total*(1+.04*r[:,2]));v=10*np.cross(np.tile([0,0,1.],(n,1)),r);q=np.stack([.008+.003*r[:,1],.015-.004*r[:,1]])
A=m.encode_column(M,np.stack([v,-.4*v]),q,T);B,hh=run(m,'coupled_thermal',A,7200)
ck('gravity PE exchanges with E',abs(hh['PE_change_J'])>1e10,hh['PE_change_J'])
ck('coupled pressure and convection active',hh['upward_pressure_mass']+hh['downward_pressure_mass']>1e10 and hh['symmetric_convective_mass']>1e10,hh)
# direct pressure sign from horizontal heat at fixed mass, no momentum and no rotation.
T=np.stack([285+10*r[:,0],285+10*r[:,0]]);M=np.full((2,n),1000.);A=m.encode_column(M,zero,q,T,rot=0);d,_=m.h_rhs(A,0,0,G0);pe=d[:,3]/m.coslat;acc=(pe[:,None]*m.east+d[:,1,None]*m.north)/M[0,:,None];grad=tangent(np.tile([1.,0,0],(n,1)),r)
ck('thermal pressure downhill',np.max(dot(acc,grad))<1e-12,float(np.max(dot(acc,grad))))
arrays.update(r=r,area=m.area)
np.savez_compressed('atmos-arrays.npz',**arrays);out={'scope':'dry ideal-gas fixed-height two slabs with explicit vertical interface-pressure and instability exchange law, true g z M in total E, horizontal dynamics, no vertical prognostic momentum or continuum hydrostatic primitive equations','passed':sum(v['pass'] for v in checks.values()),'count':len(checks),'checks':checks,'results':rows,'sha256':hashlib.sha256(open('atmos-arrays.npz','rb').read()).hexdigest()}
open('atmos-review.json','w').write(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
