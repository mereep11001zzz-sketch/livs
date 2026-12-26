import numpy as np,json,hashlib
from energy import *
tests={};res={};arr={}
def ck(n,p,d):tests[n]={'pass':bool(p),'metric':d}
def init(mesh,m,v,q,T,rot=1):return np.stack([mesh.encode_energy(m[k],v[k],q[k],T[k],rot) for k in range(2)])
def fields(mesh,X,rot):return np.array([mesh.decode_energy(x,rot)[1] for x in X]),np.array([mesh.decode_energy(x,rot)[2] for x in X])
def report(mesh,A,B,key,rot=1):
 a=mesh.total(A);b=mesh.total(B);E=a[4]+mesh.last['external_heat_J']; d=np.abs(b-a)/np.maximum(1,np.abs(a)); ee=abs(b[4]-E)/abs(E);dry=abs((b[0]-b[2])-(a[0]-a[2]))/(a[0]-a[2]);v,T=fields(mesh,B,rot);q=B[:,:,2]/B[:,:,0]
 ck(key+' mass vapor dry',max(d[0],d[2],dry)<1e-12,[float(d[0]),float(d[2]),float(dry)])
 # nonrotating nearly-zero total A needs a physical momentum scale, not relative to zero.
 amscale=max(abs(a[3]),mesh.radius*a[0]*300);ax=abs(b[3]-a[3])/amscale
 ck(key+' axial conservation',ax<1e-12,float(ax));ck(key+' energy ledger',ee<1e-12,float(ee));ck(key+' positive mass T water',B[:,:,0].min()>0 and T.min()>0 and q.min()>=-1e-12 and q.max()<=1+1e-12,[float(B[:,:,0].min()),float(T.min()),float(q.min()),float(q.max())])
 row={'mass_vapor_rel':float(max(d[0],d[2])),'dry_rel':float(dry),'energy_rel':float(ee),'axial_rel_scaled':float(ax),'min_T_K':float(T.min()),'max_T_K':float(T.max()),'max_speed_m_s':float(np.max(np.linalg.norm(v,axis=2))),**mesh.last};res[key]=row;arr[key+'_initial']=A;arr[key+'_final']=B
 return row
m=EnergyMesh(2);n=len(m.r);M=np.full(n,M0);zero=np.zeros((2,n,3));q=np.full((2,n),.01);masses=np.stack([.65*M,.35*M]);T=np.full((2,n),285.)
A=init(m,masses,zero,q,T);B=m.evolve(A,21600,1200);row=report(m,A,B,'uniform_rest');ck('uniform static pressure T',row['max_speed_m_s']<1e-8 and abs(row['max_T_K']-285)<1e-9,row)
# Specified uneven temperature, initially zero velocity and uniform masses: pressure
# must actually accelerate from warm high pressure to cooler low pressure.
T=np.stack([285+5*m.r[:,2],285-3*m.r[:,2]]);A=init(m,masses,zero,q,T,rot=0)
d,_=m.hflux(A[0],rot=0);pn_acc=d[:,1]/A[0,:,0];test=np.abs(m.r[:,2])<.9
ck('thermal pressure downhill direction',np.max(pn_acc[test])<0,float(np.max(pn_acc[test])))
B=m.evolve(A,3600,1800,rot=0);row=report(m,A,B,'thermal_pressure',rot=0);ck('temperature generates wind',row['max_speed_m_s']>.1,row['max_speed_m_s']);ck('temperature evolves',np.max(np.abs(fields(m,B,0)[1]-T))>.001,float(np.max(np.abs(fields(m,B,0)[1]-T))))
# Isolated vertical shear mixing, analytic kinetic to internal energy conversion.
v=30*np.cross(np.tile([0.,0.,1.],(n,1)),m.r);A=init(m,masses,np.stack([v,-v]),q,np.full((2,n),285.));B,heat=m.mixing(A,1200,600)
def kin(X):return sum(float(np.dot(m.area,m.decode_energy(l)[3])) for l in X)
def inte(X):return float(m.total(X)[4]-kin(X))
lost=kin(A)-kin(B);gain=inte(B)-inte(A);ck('mix analytic kinetic loss matches returned heat',abs(lost-heat)/max(1,heat)<1e-12,float(abs(lost-heat)/max(1,heat)));ck('mix internal energy gains removed kinetic',abs(gain-heat)/max(1,heat)<1e-10,float(abs(gain-heat)/max(1,heat)));ck('mix total energy exactly conserved',abs(m.total(B)[4]-m.total(A)[4])/m.total(A)[4]<1e-12,float(abs(m.total(B)[4]-m.total(A)[4])/m.total(A)[4]))
res['pure_vertical_mix']={'kinetic_removed_J':lost,'internal_gain_J':gain,'analytic_return_J':heat,'min_temp_increase_K':float((fields(m,B,1)[1]-285).min())};arr['mix_initial']=A;arr['mix_final']=B
# Combined pressure and shear, with water tracer gradient and explicit heating.
T=np.stack([285+4*m.r[:,2],275-3*m.r[:,2]]);Q=np.stack([.008+.003*m.r[:,0],.012-.004*m.r[:,0]])
A=init(m,masses,np.stack([v,-.4*v]),Q,T);H=np.stack([np.full(n,12.),np.full(n,-3.)]);B=m.evolve(A,21600,1800,rot=1,heat=H);row=report(m,A,B,'coupled_forced');ck('coupled vertical heat produced',row['vertical_kinetic_to_internal_expected_J']>0,row['vertical_kinetic_to_internal_expected_J'])
# Weak adiabatic l=1 sound wave on nonrotating sphere; same fractions, no mixing.
conv=[];amp=1e-5;c=np.sqrt(GAMMA*RD*285);om=c*np.sqrt(2)/R;duration=np.pi/(3*om)
for level in [1,2,3,4]:
 m2=EnergyMesh(level);n2=len(m2.r);y=m2.r[:,2];mass=M0*(1+amp*y);T=285*(mass/M0)**(GAMMA-1)
 A=init(m2,np.stack([.65*mass,.35*mass]),np.zeros((2,n2,3)),np.full((2,n2),.01),np.stack([T,T]),0);B=m2.evolve(A,duration,np.inf,rot=0)
 expect=M0*(1+amp*y*np.cos(om*duration));grad=tangent(np.tile([0.,0.,1.],(n2,1)),m2.r);uv=-(c*c*amp/(R*om))*np.sin(om*duration)*grad
 vb,_=fields(m2,B,0);err=m2.rms((B[:,:,0].sum(0)-expect)/(M0*amp));ve=m2.rms(np.linalg.norm(vb[0]-uv,axis=1)/(c*amp));conv.append({'cells':n2,'normalized_mass_error':float(err),'normalized_velocity_error':float(ve),'energy_rel':float(abs(m2.total(B)[4]-m2.total(A)[4])/m2.total(A)[4]),'steps':m2.last['steps']})
res['acoustic']=conv
ck('acoustic mass refinement',all(a['normalized_mass_error']>b['normalized_mass_error'] for a,b in zip(conv,conv[1:])),conv)
ck('acoustic velocity refinement',all(a['normalized_velocity_error']>b['normalized_velocity_error'] for a,b in zip(conv,conv[1:])),conv)
ck('acoustic total energy',max(r['energy_rel'] for r in conv)<1e-12,max(r['energy_rel'] for r in conv))
arr.update(r=m.r,area=m.area)
np.savez_compressed('energy-arrays.npz',**arr)
out={'scope':'two compressible ideal-gas sheets on flat sphere; prognostic energy+active pressure and parameterized vertical heat return; not hydrostatic primitive equations, vapor passive, no climatology','passed':sum(x['pass'] for x in tests.values()),'count':len(tests),'tests':tests,'results':res,'array_sha256':hashlib.sha256(open('energy-arrays.npz','rb').read()).hexdigest()}
open('energy-review.json','w').write(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
