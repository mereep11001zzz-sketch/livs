import sys,json,hashlib,collections,numpy as np
from pathlib import Path
root=Path('/workspace/scratch/b46886e90ef6/w118-sphere-flux')
sys.path.insert(0,str(root))
from sphere import *
report={}
for level in (1,2,3,4):
 m=Mesh(level); r=m.r; N=len(r); E=len(m.i)
 t=m.vertices[m.faces]
 orient=dot(t[:,0],np.cross(t[:,1],t[:,2]))
 raw=collections.defaultdict(list)
 for q,(a,b,c) in enumerate(m.faces):
  for x,y in ((a,b),(b,c),(c,a)):
   raw[tuple(sorted((x,y)))].append(np.sign(y-x)*np.sign(orient[q]))
 norms=dot(m.n,m.rj-m.ri)
 rng=np.random.default_rng(31); ve=tangent(rng.normal(size=(E,3)),m.ri); vE=pt(ve,m.ri,m.edge); v2=pt(vE,m.edge,m.ri)
 z=8500*np.maximum(0,r[:,1])**4
 a=state(M0*np.exp(-G*z/C2),np.zeros((N,3)),np.full(N,.01))
 residual=m.rhs(a,z); q=.01+.005*r[:,0]; v=tangent(rng.normal(0,10,(N,3)),r)
 b=state(M0*(1+.02*r[:,2]),v,q); db=m.rhs(b,z)
 integral=np.dot(m.area,db[:,[0,4]])
 scale=np.dot(m.area,np.abs(db[:,[0,4]]))
 c=m.rotate(b,1391,1); v1=c[:,1:4]/c[:,0,None]
 rr=np.cross(r,v); speed=np.linalg.norm(v,axis=1)
 # expected angle sign: cos/sin rotate about r by -f t
 signcheck=dot(v1,rr)*m.f
 d0=m.rhs(state(M0*(1+.0001*r[:,2]),np.zeros_like(v),q),np.zeros(N))
 gr=tangent(np.tile([0,0,1.],(N,1)),r)
 slope=dot(d0[:,1:4],gr)
 report[str(level)]={'area_rel':abs(m.area.sum()/(4*np.pi*R*R)-1),'area_min':m.area.min(),'Euler':len(m.vertices)-E+N,'edge_count':E,'outward_faces':int((orient>0).sum()),'inward_faces':int((orient<0).sum()),'oriented_pair_errors_after_sign_repair':sum(len(x)!=2 or sum(x)!=0 for x in raw.values()),'edge_orientation_min':norms.min(),'edge_mid_tangency_max':np.max(np.abs(dot(m.n,m.edge))),'parallel_transport_roundtrip_error':np.max(np.linalg.norm(ve-v2,axis=1)),'parallel_transport_norm_error':np.max(np.abs(np.linalg.norm(ve,axis=1)-np.linalg.norm(vE,axis=1))),'terrain_equilibrium_rhs_mass_max':np.max(np.abs(residual[:,0])),'terrain_equilibrium_rhs_momentum_max':np.max(np.linalg.norm(residual[:,1:4],axis=1)),'mass_tracer_flux_cancellation_rel_abs':[float(v) for v in np.abs(integral/scale)],'coriolis_nonzero_lat_wrong_sign_count':int(np.sum(signcheck>1e-12)),'coriolis_norm_max_error':np.max(np.abs(speed-np.linalg.norm(v1,axis=1))),'pressure_force_wrong_sign_count':int((slope>1e-12).sum())}
# time-only convergence vs fine dt same mesh, separate spatial
mesh=Mesh(2); n=len(mesh.r); tr=.01+.005*mesh.r[:,0]; z=np.zeros(n); u=state(M0*(1+.001*mesh.r[:,2]),np.zeros((n,3)),tr)
vs=[]
for cfl in (.35,.175,.0875,.04375):
 w,steps=mesh.evolve(u,z,3600,cfl=cfl)
 vs.append((cfl,steps,w))
ref=vs[-1][2]
report['time_refinement']=[{'cfl':cfl,'steps':steps,'mass_rms_pa_error':float(mesh.rms((w[:,0]-ref[:,0])*G)),'velocity_rms_error':float(mesh.rms(np.linalg.norm(w[:,1:4]/w[:,0,None]-ref[:,1:4]/ref[:,0,None],axis=1)))} for cfl,steps,w in vs[:-1]]
report['source_sha256']=hashlib.sha256((root/'sphere.py').read_bytes()).hexdigest()
print(json.dumps(report,indent=2,default=float))
