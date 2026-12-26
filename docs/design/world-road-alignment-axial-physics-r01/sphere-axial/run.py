import numpy as np, json, hashlib, time
from axial import *
Mesh=AxialMesh
results={}; arr={}; checks={}
def ck(name,yes,metric=None): checks[name]={'pass':bool(yes),'metric':metric}
def err(mesh,old,new): return float(np.max(np.abs(mesh.totals(new)-mesh.totals(old))/mesh.totals(old)))
def diag(mesh,U):
 return {'min_ps_Pa':float(U[:,0].min()*G),'max_ps_Pa':float(U[:,0].max()*G),'max_speed_m_s':float((np.linalg.norm(U[:,1:4],axis=1)/U[:,0]).max()),'min_q':float((U[:,4]/U[:,0]).min()),'max_q':float((U[:,4]/U[:,0]).max()),'tangent_residual':float(np.max(np.abs(dot(U[:,1:4],mesh.r))))}
m=Mesh(3); n=len(m.r); z=np.zeros(n); v=np.zeros((n,3)); q=np.full(n,.01)
sphere_area=4*np.pi*R**2; aerr=abs(m.area.sum()/sphere_area-1)
ck('sphere exact area',aerr<1e-12,float(aerr)); ck('closed shared edges',len(m.i)*2==3*n,len(m.i))
ck('unique faces',len(np.unique(np.sort(m.faces,axis=1),axis=0))==len(m.faces),n)
ck('Euler sphere topology',len(m.vertices)-len(m.i)+n==2,len(m.vertices)-len(m.i)+n)
ck('edge normals tangent',np.max(np.abs(dot(m.n,m.edge)))<1e-12,float(np.max(np.abs(dot(m.n,m.edge)))))
for mountain in [False,True]:
 z=8500*np.maximum(0,m.r[:,1])**4 if mountain else np.zeros(n)
 U=state(M0*np.exp(-G*z/C2),v,q); V,steps=m.evolve(U,z,21600)
 metric=diag(m,V); metric['conservation_rel']=err(m,U,V); metric['ps_change_Pa']=float(np.max(np.abs(V[:,0]-U[:,0]))*G); metric['steps']=steps
 key='mountain_rest' if mountain else 'flat_rest'
 metric['axial_ledger']=m.last_ledger; results[key]=metric; ck(key+' rest',metric['max_speed_m_s']<1e-9 and metric['ps_change_Pa']<1e-7,metric); ck(key+' conservation',metric['conservation_rel']<1e-12,metric['conservation_rel'])
 arr[key+'_initial']=U; arr[key+'_final']=V; arr[key+'_terrain']=z
# coriolis-only exact kinetic norm test
rng=np.random.default_rng(108); U=state(np.full(n,M0),tangent(rng.normal(0,10,(n,3)),m.r),q)
V=m.rotate(U,43200,1); e=np.max(np.abs(np.linalg.norm(V[:,1:4],axis=1)-np.linalg.norm(U[:,1:4],axis=1)))
ck('Coriolis norm and tangent',e<1e-8 and np.max(np.abs(dot(V[:,1:4],m.r)))<1e-8,float(e))
# global pressure perturbation, flow response and tracer
z=np.zeros(n); q=.01+.005*m.r[:,0]
U=state(M0*(1+.025*m.r[:,2]),v,q); V,steps=m.evolve(U,z,21600,rot=1)
metric=diag(m,V); metric['conservation_rel']=err(m,U,V); metric['ps_change_Pa']=float(np.max(np.abs(V[:,0]-U[:,0]))*G); metric['steps']=steps
metric['axial_ledger']=m.last_ledger; results['pressure_response']=metric
ck('pressure drives momentum',metric['max_speed_m_s']>.01 and metric['ps_change_Pa']>10,metric)
ck('response mass/vapor/dry conservation',metric['conservation_rel']<1e-12,metric['conservation_rel'])
ck('tracer bounds',metric['min_q']>=q.min()-1e-12 and metric['max_q']<=q.max()+1e-12,[metric['min_q'],metric['max_q']])
ck('tangent constraint',metric['tangent_residual']<1e-8,metric['tangent_residual'])
arr['pressure_initial']=U;arr['pressure_final']=V
# Acoustic l=1 spherical small-amplitude analytic solution, no rotation
conv=[]; amp=1e-5; omega=C*np.sqrt(2)/R; duration=np.pi/(3*omega)
for lev in [1,2,3,4]:
 mesh=Mesh(lev); n=len(mesh.r); y=mesh.r[:,2]; grad=tangent(np.tile([0.,0.,1.],(n,1)),mesh.r)
 u=state(M0*(1+amp*y),np.zeros((n,3)),np.full(n,.01))
 exact=M0*(1+amp*y*np.cos(omega*duration)); ev=-(C2*amp/(R*omega))*np.sin(omega*duration)*grad
 w,steps=mesh.evolve(u,np.zeros(n),duration,rot=0); wv=w[:,1:4]/w[:,0,None]
 row={'level':lev,'cells':n,'steps':steps,'mass_error_normalized':mesh.rms((w[:,0]-exact)/(M0*amp)),'velocity_error_normalized':mesh.rms(np.linalg.norm(wv-ev,axis=1)/(C*amp)),'conservation_rel':err(mesh,u,w)}
 conv.append(row)
results['acoustic_convergence']=conv
ck('wave mass refinement',all(x['mass_error_normalized']>y['mass_error_normalized'] for x,y in zip(conv,conv[1:])),conv)
ck('wave velocity refinement',all(x['velocity_error_normalized']>y['velocity_error_normalized'] for x,y in zip(conv,conv[1:])),conv)
ck('wave global mass conservation',max(x['conservation_rel'] for x in conv)<1e-12,max(x['conservation_rel'] for x in conv))
# Rotating zonal pressure-balanced initial state; diffusion/refinement measured, no pass claimed until criterion
jet=[]
for lev in [2,3,4]:
 mesh=Mesh(lev); n=len(mesh.r); r=mesh.r; U0=20.; v=U0*np.cross(np.tile([0.,0.,1.],(n,1)),r)
 mass=M0*np.exp(-(U0**2+2*OMEGA*R*U0)*r[:,2]**2/(2*C2)); u=state(mass,v,np.full(n,.01))
 w,steps=mesh.evolve(u,np.zeros(n),21600); wv=w[:,1:4]/w[:,0,None]
 angular=lambda s: float(np.dot(mesh.area,R*np.cross(r,s[:,1:4])[:,2]+OMEGA*R**2*(1-r[:,2]**2)*s[:,0]))
 row={'level':lev,'cells':n,'steps':steps,'velocity_rms_error_m_s':mesh.rms(np.linalg.norm(wv-v,axis=1)),'pressure_rms_error_Pa':mesh.rms((w[:,0]-u[:,0])*G),'absolute_axial_angular_momentum_rel_change':(angular(w)-angular(u))/angular(u),'mass_conservation_rel':err(mesh,u,w),'axial_ledger':mesh.last_ledger}
 jet.append(row)
 if lev==3: arr['jet_initial']=u; arr['jet_final']=w
results['rotating_jet']=jet
ck('jet velocity refinement',all(x['velocity_rms_error_m_s']>y['velocity_rms_error_m_s'] for x,y in zip(jet,jet[1:])),jet)
ck('jet <=1m/s RMS after 6h',jet[-1]['velocity_rms_error_m_s']<=1,jet[-1]['velocity_rms_error_m_s'])
ck('jet axial absolute momentum <=0.1% drift',abs(jet[-1]['absolute_axial_angular_momentum_rel_change'])<=.001,jet[-1]['absolute_axial_angular_momentum_rel_change'])
mesh=Mesh(3); arr.update(r=mesh.r,faces=mesh.faces,vertices=mesh.vertices,area=mesh.area,edge_i=mesh.i,edge_j=mesh.j,edge_mid=mesh.edge,edge_normal=mesh.n,edge_length=mesh.L)
np.savez_compressed('sphere-arrays.npz',**arr)
out={'scope':'isothermal horizontal column with conservative absolute axial flux; not climate/multilayer coupling', 'radius_m':R,'gravity':G,'temperature_K':285,'omega':OMEGA,'pass':sum(x['pass'] for x in checks.values()),'checks':len(checks),'results':results,'tests':checks,'array_sha256':hashlib.sha256(open('sphere-arrays.npz','rb').read()).hexdigest()}
open('sphere-review.json','w').write(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
