import json,hashlib,numpy as np
from hydro import *
checks={};rows={};arr={}
def check(n,c,v):checks[n]={'pass':bool(c),'metric':v}
def run(m,name,X0,duration,rot=1,gravity=True,cfl=.25):
 X,k,r=m.advance(X0,duration,rot,gravity,cfl);a=m.budget_h(X0);b=m.budget_h(X);scale=np.maximum(1,np.abs(a));scale[3]=max(abs(a[3]),m.radius*a[0]*300)
 q=(b-a)/scale;h0,v0,b0,p0,k0=m.fields(X0,rot);h,v,b,p,ke=m.fields(X,rot)
 diag={'steps':k,'rejected_steps':r,'mass_A_E_relative_error':q[[0,3,4]].tolist(),'min_depth_m':float(h.min()),'min_b_m_s2':float(b.min()),'depth_RMS_change_m':float(m.rms(h-h0)),'velocity_RMS_m_s':float(m.rms(np.linalg.norm(v,axis=1))),'max_speed_m_s':float(np.linalg.norm(v,axis=1).max()),'gravitational_PE_change_J':float(np.dot(m.area,p-p0)),'KE_change_J':float(np.dot(m.area,ke-k0)),'max_depth_abs_change_m':float(np.max(np.abs(h-h0))),'effective_pressure_buoyancy_enabled':bool(gravity),'stored_energy_buoyancy_range':[float(b.min()),float(b.max())]}
 rows[name]=diag;check(name+' mass/AM/E',max(abs(q[[0,3,4]]))<1e-12,q[[0,3,4]].tolist());check(name+' positive',bool(m.valid(X,rot,gravity)),[float(h.min()),float(b.min())]);return X,diag
m=HydroMesh(3);n=len(m.r);r=m.r;zero=np.zeros_like(r);h=np.full(n,H0)
X=m.encode_h(h,zero,B0);Y,row=run(m,'rest',X,21600);check('rest static',row['max_speed_m_s']<1e-9 and row['max_depth_abs_change_m']<1e-9,row)
# Same depth with variable effective reduced gravity; temperature anomaly is proxy b=g α ΔT, not gas EOS.
b=B0*(1+.10*r[:,0]);X=m.encode_h(h,zero,b,0);d,_=m.rhs_h(X,0);pe=d[:,3]/m.coslat;acc=(pe[:,None]*m.east+d[:,1,None]*m.north)/X[:,0,None];grad=tangent(np.tile([1.,0,0],(n,1)),r)
check('thermal force downhill',np.max(dot(acc,grad))<1e-12,float(np.max(dot(acc,grad))))
Y,row=run(m,'thermal',X,21600,0);check('thermal depth and flow feedback',row['depth_RMS_change_m']>.01 and row['velocity_RMS_m_s']>.01,row);check('thermal PE to KE',row['gravitational_PE_change_J']<0 and row['KE_change_J']>0,row)
arr['thermal_initial']=X;arr['thermal_final']=Y
# Matched zero-gravity force/effective buoyancy control: preserve initial depth, no thermal force by design.
Xn=X.copy();Yn,neg=run(m,'no_gravity',Xn,21600,0,False);check('negative control no response',neg['max_speed_m_s']==0 and neg['max_depth_abs_change_m']==0,neg);arr['no_gravity_initial']=Xn;arr['no_gravity_final']=Yn
# Gravity wave with fixed initial b, analytic l=1 small amplitude, zero rotation.
conv=[];amp=1e-5;c=np.sqrt(B0*H0);om=np.sqrt(2)*c/R;duration=np.pi/(3*om)
for lev in (1,2,3,4):
 mm=HydroMesh(lev);rr=mm.r;h=H0*(1+amp*rr[:,2]);xx=mm.encode_h(h,np.zeros_like(rr),B0,0);yy,k,re=mm.advance(xx,duration,0)
 H,V,bb,P,K=mm.fields(yy,0);he=H0*(1+amp*rr[:,2]*np.cos(om*duration));ge=tangent(np.tile([0,0,1.],(len(rr),1)),rr);ve=-(B0*H0*amp/(R*om))*np.sin(om*duration)*ge
 qa=mm.budget_h(xx);qb=mm.budget_h(yy)
 conv.append({'cells':len(rr),'steps':k,'rejected':re,'depth_error_normalized':float(mm.rms((H-he)/(H0*amp))),'velocity_error_normalized':float(mm.rms(np.linalg.norm(V-ve,axis=1)/(c*amp))),'energy_rel_error':float(abs(qb[4]-qa[4])/qa[4]),'buoyancy_rms_change':float(mm.rms(bb-B0))})
check('gravity wave depth convergence',all(a['depth_error_normalized']>b['depth_error_normalized'] for a,b in zip(conv,conv[1:])),conv)
check('gravity wave wind convergence',all(a['velocity_error_normalized']>b['velocity_error_normalized'] for a,b in zip(conv,conv[1:])),conv)
check('wave energy',max(x['energy_rel_error'] for x in conv)<1e-12,max(x['energy_rel_error'] for x in conv));rows['gravity_wave']=conv
# Moderate nonuniform thermal buoyancy, depth + rotating flow positive state and source-free budgets.
h=H0*(1+.15*r[:,2]);b=B0*(1+.10*r[:,0]);v=3*np.cross(np.tile([0,0,1.],(n,1)),r);X=m.encode_h(h,v,b);Y,row=run(m,'rotating_stress',X,21600);arr['stress_initial']=X;arr['stress_final']=Y
# Time refinement same mesh and initial condition independent of spatial.
mt=HydroMesh(2);rr=mt.r;X=mt.encode_h(H0*(1+.04*rr[:,2]),np.zeros_like(rr),B0*(1+.05*rr[:,0]),0);sol=[]
for cfl in (.25,.125,.0625,.03125):
 y,k,re=mt.advance(X,7200,0,cfl=cfl);sol.append((cfl,k,y))
ref=sol[-1][2];hr,vr,br,_,_=mt.fields(ref,0);time=[]
for c,k,y in sol[:-1]:
 h,v,b,_,_=mt.fields(y,0);time.append({'cfl':c,'steps':k,'depth_RMS_error_m':float(mt.rms(h-hr)),'velocity_RMS_error_m_s':float(mt.rms(np.linalg.norm(v-vr,axis=1)))})
rows['time_refinement']=time;check('time convergence',all(a['depth_RMS_error_m']>b['depth_RMS_error_m'] and a['velocity_RMS_error_m_s']>b['velocity_RMS_error_m_s'] for a,b in zip(time,time[1:])),time)
arr.update(r=r,area=m.area)
np.savez_compressed('hydro-arrays.npz',**arr)
out={'scope':'thermal reduced-gravity shallow water, flat spherical free surface, prognostic gravitational PE+KE, not gas atmosphere or multilayer hydrostatic primitive equations','passed':sum(v['pass'] for v in checks.values()),'count':len(checks),'checks':checks,'results':rows,'sha256':hashlib.sha256(open('hydro-arrays.npz','rb').read()).hexdigest()}
open('hydro-review.json','w').write(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
