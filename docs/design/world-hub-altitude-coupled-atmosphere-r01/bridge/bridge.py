"""One-way conservation contract: actual spherical flux → hydrostatic heat/energy readback.
No feedback of temperature/pressure work into momentum; not a climate solver.
One Euler horizontal stage plus parameterized vertical exchange; 20 spherical cells.
"""
import pathlib,sys,json,hashlib,numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'w120-sphere'),str(root/'w120-thermo-coupling')]
from layered import *
import coupling as tc
import thermo119 as th
# Explicit contract: same gravity in this *bridge experiment*, thermal module
# defaults remain unchanged; finite rigid lid p_top differs from zero-top layer diagnostic.
th.G=G
mesh=LayerMesh(0);n=len(mesh.r);frac=.65+.035*mesh.r[:,0];M=M0*(1+.008*mesh.r[:,2]);v=9*np.cross(np.tile([0.,0.,1.],(n,1)),mesh.r)
U=np.stack([state(frac*M,v,.008+.001*mesh.r[:,1]),state((1-frac)*M,-.4*v,.012-.001*mesh.r[:,1])])
X=mesh.encode_layers(U);z=np.zeros(n);lid=16000.;dt=45.
def cols_from(X):
 cols=[]
 for i in range(n):
  m=X[::-1,i,0];q=X[::-1,i,2]/m
  a=th.state(m,[320.,295.],q,[.1,.2]);cols.append(tc.make(a,lid))
 return cols
cols=cols_from(X)
def totals(C):return np.sum(np.array([c['U'] for c in C])*mesh.area[:,None,None],axis=(0,1))
def match(C,X):
 # thermo: top→bottom; spherical: bottom→top; compare m and Q only.
 a=np.stack([c['U'] for c in C]).transpose(1,0,2)[::-1,:,:2]
 b=X[:,:,[0,2]]
 return float(np.max(np.abs(a-b)/np.maximum(1,np.abs(b))))
def reconstruct(pre,old):
 return [tc.reconstruct(p,c['height'],c['p'],old=c)[0] for p,c in zip(pre,old)]
def spec_h(c,k,face=None):
 T=th.column(c['a'],c['p']);m=c['U'][k,0];q=c['a'][k,2];rr=c['a'][k,3]
 if face is None:
  h=(T['internal'][k]+T['potential'][k])/m+T['R'][k]*T['Tmean'][k]
 else:
  TT=T['Tbottom'][k] if face=='bottom' else T['Ttop'][k]
  h=T['cv'][k]*TT+th.EV*q+th.G*T['z'][1]+T['R'][k]*TT
 return np.array([1,q,rr,h])
# actual shared spherical mass flux from evaluated momentum state
d,o,t=mesh.hflux(X,z,rot=1);fm=mesh.last_face_mass_flux.copy(); assert dt*o.max()<.9
B=X+dt*d;assert mesh.layers_positive(B)
pre=np.stack([c['U'] for c in cols]); hf=np.zeros((2,len(mesh.i),4))
for k in range(2):
 tk=1-k
 for e,(i,j) in enumerate(zip(mesh.i,mesh.j)):
  donor=i if fm[k,e]>=0 else j
  f=dt*mesh.L[e]*fm[k,e]*spec_h(cols[donor],tk);hf[k,e]=f
  pre[i,tk]-=f/mesh.area[i];pre[j,tk]+=f/mesh.area[j]
C1=reconstruct(pre,cols)
# Actual parameterized relaxation transfer, followed by equal opposing mixing.
# Use mass amounts defined by the very same W120 spherical vertical kernel.
def vert(C,X,relax_tau,mix_tau):
 old=np.stack([c['U'] for c in C]);pre=old.copy();m=X[:,:,0]; M=m.sum(0)
 amount=(m[0]-.65*M)*(-np.expm1(-dt/relax_tau)) if np.isfinite(relax_tau) else np.zeros(n)
 out0=np.maximum(amount,0);out1=np.maximum(-amount,0)
 for i in range(n):
  f=out0[i]*spec_h(C[i],1,'top')-out1[i]*spec_h(C[i],0,'bottom')
  pre[i,0]+=f;pre[i,1]-=f
 C2=reconstruct(pre,C)
 B,k1=mesh.vertical(X,dt,np.inf,relax_tau)
 old=np.stack([c['U'] for c in C2]);pre=old.copy();m0,m1=B[:,:,0]
 T=m0*m1/(m0+m1)*(-np.expm1(-dt/mix_tau)) if np.isfinite(mix_tau) else np.zeros(n)
 for i in range(n):
  f=T[i]*(spec_h(C2[i],1,'top')-spec_h(C2[i],0,'bottom'))
  pre[i,0]+=f;pre[i,1]-=f
 C3=reconstruct(pre,C2)
 Y,k2=mesh.vertical(B,dt,mix_tau,np.inf)
 return C3,Y,k1,k2
C2,Y,k1,k2=vert(C1,B,3600.,1800.)
a=totals(cols);b=totals(C1);c=totals(C2);rel=lambda v:float(np.max(np.abs(v-a)/np.maximum(1,np.abs(a))))
hmatch=match(C1,B);vmatch=match(C2,Y);reph=rel(b);repv=rel(c)
res={'scope':'actual momentum-generated shared mass flux and vertical exchange fed into independent rigid-lid thermodynamic conservation/reconstruction, no thermodynamic feedback into momentum; single Euler stage 45s plus two vertical substeps','cells':n,'dt_s':dt,'gravity':th.G,'thermal_lid_height_m':lid,'sphere_top_pressure_diagnostic_Pa':0,'thermal_finite_top_pressure_initial_range_Pa':[min(x['p'] for x in cols),max(x['p'] for x in cols)],'horizontal_m_Q_match_rel':hmatch,'after_vertical_m_Q_match_rel':vmatch,'horizontal_global_mass_water_tracer_energy_rel':reph,'after_vertical_global_mass_water_tracer_energy_rel':repv,'horizontal_fluxes_nonzero':int(np.count_nonzero(fm)),'max_combined_horizontal_outflow_fraction':float(dt*o.max()),'vertical_kinetic_removed_J_unreturned':k1['kinetic_removed_J']+k2['kinetic_removed_J'],'pass':bool(max(hmatch,vmatch,reph,repv)<1e-10),'thermal_temperature_feedback':False,'kinetic_to_heat_return':False}
np.savez_compressed('bridge-arrays.npz',sphere_initial=X,sphere_horizontal=B,sphere_final=Y,thermal_initial=np.stack([c['U'] for c in cols]),thermal_horizontal=np.stack([c['U'] for c in C1]),thermal_final=np.stack([c['U'] for c in C2]),area=mesh.area,face_i=mesh.i,face_j=mesh.j,face_mass_flux=fm,face_extensive=hf)
res['array_sha256']=hashlib.sha256(open('bridge-arrays.npz','rb').read()).hexdigest()
open('bridge-review.json','w').write(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
