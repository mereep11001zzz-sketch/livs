import sys,json,numpy as np
from pathlib import Path
root=Path('/workspace/scratch/b46886e90ef6/w118-sphere-flux');sys.path.insert(0,str(root))
from sphere import *
rows=[]
for lev in (2,3):
 mesh=Mesh(lev);r=mesh.r;n=len(r);z=np.zeros(n);q=np.full(n,.01)
 v=20*np.cross(np.tile([0,0,1],(n,1)),r)
 m=M0*np.exp(-(20**2+2*OMEGA*R*20)*r[:,2]**2/(2*C2))
 a=state(m,v,q)
 b,steps=mesh.evolve(a,z,21600)
 def budgets(u):
  mass=u[:,0]; v=u[:,1:4]/mass[:,None]
  ke=.5*mass*np.sum(v*v,axis=1); free=C2*(mass*np.log(mass/M0)-mass+M0)
  am_rel=R*np.cross(r,u[:,1:4])[:,2]; am_plan=OMEGA*R**2*(1-r[:,2]**2)*mass
  return np.dot(mesh.area,np.stack([ke,ke+free,am_rel,am_rel+am_plan],axis=1))
 p=budgets(a); t=budgets(b)
 rows.append({'level':lev,'steps':steps,'relative_changes':dict(zip(('kinetic_energy','isothermal_free_energy','relative_axial_momentum','absolute_axial_momentum'),((t-p)/p).tolist()))})
print(json.dumps(rows,indent=2))
