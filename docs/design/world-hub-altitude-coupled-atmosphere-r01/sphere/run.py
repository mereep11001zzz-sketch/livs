import numpy as np,json,hashlib
from layered import *
check={};result={};arrays={}
def ck(n,p,d):check[n]={'pass':bool(p),'metric':d}
def rel(a,b):return float(np.max(np.abs(a-b)/np.maximum(1,np.abs(a))))
def vel(U):return U[:,:,1:4]/U[:,:,0,None]
def record(mesh,initial,final,key):
 b=mesh.budget(initial);a=mesh.budget(final); torque=mesh.last['torque_integral_by_layer'];tot=b.sum(0);end=a.sum(0)
 massq=rel(tot[[0,2]],end[[0,2]]); dry=abs((end[0]-end[2])-(tot[0]-tot[2]))/(tot[0]-tot[2]);ax=abs(end[3]-tot[3]-sum(torque))/max(1,abs(tot[3]))
 qi=final[:,:,4]/final[:,:,0]; row={'mass_vapor_rel':massq,'dry_rel':float(dry),'axial_ledger_rel':float(ax),'max_speed_m_s':float(np.linalg.norm(vel(final),axis=2).max()),'min_q':float(qi.min()),'max_q':float(qi.max()),**mesh.last}
 vd=np.array(mesh.last['vertical_transfer_into_layer0']); vledger=np.stack([vd,-vd]); residual=a-b-vledger; residual[:,3]-=np.array(torque)
 layer_budget=float(np.max(np.abs(residual[:,[0,2,3]])/np.maximum(1,np.abs(b[:,[0,2,3]]))))
 row['layer_mass_vapor_axial_ledger_rel']=layer_budget;ck(key+' individual layer budget',layer_budget<1e-12,layer_budget)
 ck(key+' local kinetic ledger',mesh.last['max_kinetic_ledger_rel_residual']<1e-12,mesh.last['max_kinetic_ledger_rel_residual'])
 result[key]=row;ck(key+' global mass/vapor/dry',max(massq,dry)<1e-12,[massq,float(dry)])
 ck(key+' total axial torque ledger',ax<1e-12,float(ax));ck(key+' positivity',final[:,:,0].min()>0 and qi.min()>=-1e-12 and qi.max()<=1+1e-12,[float(final[:,:,0].min()),float(qi.min()),float(qi.max())])
 ck(key+' vertical column conservation',mesh.last['max_vertical_column_residual']<1e-12,mesh.last['max_vertical_column_residual'])
 arrays[key+'_initial']=initial;arrays[key+'_final']=final
 return row
m=LayerMesh(3);n=len(m.r);z=8500*np.maximum(0,m.r[:,1])**4;mass=M0*np.exp(-G*z/C2);zero=np.zeros((n,3));q=np.full(n,.01)
U=np.stack([state(.65*mass,zero,q),state(.35*mass,zero,q)]);V=m.evolve2(U,z,21600,900,1800)
r=record(m,U,V,'mountain_rest');r['pressure_change_Pa']=float(np.max(np.abs(m.pressure_interfaces(V)-m.pressure_interfaces(U))));ck('mountain rest static',r['max_speed_m_s']<1e-8 and r['pressure_change_Pa']<1e-7,[r['max_speed_m_s'],r['pressure_change_Pa']])
# Pure vertical donor transport: analytic shear mixing, no horizontal motion.
v=10*np.cross(np.tile([0.,0.,1.],(n,1)),m.r);M=np.full(n,M0);U=np.stack([state(.65*M,v,q),state(.35*M,-v,q*2)]);X=m.encode_layers(U);Y,vinfo=m.vertical(X,1200,600,np.inf);V=m.decode_layers(Y);expected=np.exp(-2)
shear0=np.linalg.norm(vel(U)[0]-vel(U)[1],axis=1);shear=np.linalg.norm(vel(V)[0]-vel(V)[1],axis=1);err=float(np.max(np.abs(shear-shear0*expected)))
ck('vertical analytic shear',err<1e-10,err);ck('vertical local budgets',vinfo['column_residual']<1e-12,vinfo['column_residual']);ck('vertical nonnegative kinetic removal',vinfo['kinetic_removed_J']>0,vinfo['kinetic_removed_J'])
arrays['mix_initial']=U;arrays['mix_final']=V
# One-way mass relaxation with exact closed-form target.
U=np.stack([state(.85*M,v,q),state(.15*M,-v,q*2)]);X=m.encode_layers(U);Y,vinfo=m.vertical(X,600,np.inf,600);rr=.65+.20*np.exp(-1);err=float(np.max(np.abs(Y[0,:,0]/Y[:,:,0].sum(0)-rr)))
ck('vertical mass fraction analytic',err<1e-12,err);ck('vertical mass adjustment budgets',vinfo['column_residual']<1e-12,vinfo['column_residual'])
# Uniform fractions + equal velocities exactly reduce to previous one-layer model.
z=np.zeros(n);v=20*np.cross(np.tile([0.,0.,1.],(n,1)),m.r);mass=M0*np.exp(-(20**2+2*OMEGA*R*20)*m.r[:,2]**2/(2*C2));S=state(mass,v,q)
one=AxialMesh(3);V1,ns=one.evolve(S,z,3600);U=np.stack([.65*S,.35*S]);V=m.evolve2(U,z,3600,900,1800);r=record(m,U,V,'barotropic_equivalence')
e=float(np.max(np.abs(V.sum(0)-V1)/np.maximum(1,np.abs(V1))));ck('barotropic one-layer reduction',e<1e-8,e)
# Variable-layer fractions, shear, water + pressure response with vertical transfer.
frac=.65+.16*m.r[:,0];mass=M0*(1+.025*m.r[:,2]);v=18*np.cross(np.tile([0.,0.,1.],(n,1)),m.r)
U=np.stack([state(frac*mass,v,.007+.002*m.r[:,1]),state((1-frac)*mass,-.5*v,.014-.004*m.r[:,1])]);V=m.evolve2(U,z,21600,1800,3600)
r=record(m,U,V,'coupled_shear');s0=m.rms(np.linalg.norm(vel(U)[0]-vel(U)[1],axis=1));s1=m.rms(np.linalg.norm(vel(V)[0]-vel(V)[1],axis=1));ck('coupled shear decreases',s1<s0,[s0,s1]);ck('coupled pressure evolves',np.max(np.abs(m.pressure_interfaces(V)-m.pressure_interfaces(U)))>10,float(np.max(np.abs(m.pressure_interfaces(V)-m.pressure_interfaces(U)))) )
ck('coupled mixing kinetic ledger nonnegative',r['vertical_kinetic_removed_J']>=0,r['vertical_kinetic_removed_J'])
# Non-axisymmetric mountain and unequal humidity; atmospheric axial changes are allowed by terrain torque.
z=4000*np.maximum(0,m.r[:,1])**2;mass=M0*np.exp(-G*z/C2)*(1+.07*m.r[:,0]);v=15*np.cross(np.tile([0.,0.,1.],(n,1)),m.r);U=np.stack([state(.7*mass,v,q),state(.3*mass,-v,q*1.5)]);V=m.evolve2(U,z,3600,1800,3600);r=record(m,U,V,'terrain_torque');ck('nonaxisymmetric torque measurable',abs(sum(r['torque_integral_by_layer']))>1e12, sum(r['torque_integral_by_layer']))
# Pressure layer ordering/closure.
p=m.pressure_interfaces(V);ck('pressure diagnostic positive monotonic',np.all(p[0]>p[1]) and np.all(p[1]>p[2]) and np.max(np.abs((p[0]-p[1])/G-V[0,:,0]))<1e-10,float(np.max(np.abs((p[0]-p[1])/G-V[0,:,0]))))
arrays.update(r=m.r,area=m.area,terrain=z,terrain_pressure_interfaces=p)
np.savez_compressed('layered-arrays.npz',**arrays)
out={'scope':'two interacting isothermal mass layers with shared barotropic pressure, parameterized vertical exchange; not full thermodynamics, hydrostatic primitive equations or climate','passed':sum(x['pass'] for x in check.values()),'count':len(check),'tests':check,'results':result,'array_sha256':hashlib.sha256(open('layered-arrays.npz','rb').read()).hexdigest()}
open('layered-review.json','w').write(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
