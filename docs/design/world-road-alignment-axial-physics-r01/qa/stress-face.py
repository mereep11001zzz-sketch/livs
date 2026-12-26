import json, sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'w119-sphere-face'))
from axial import *
mesh=AxialMesh(2);r=mesh.r;n=len(r)
z=8500*np.maximum(0,r[:,0])**4
mass=M0*np.exp(-G*z/C2)*np.where(r[:,2]>0,2,.35)
# sharp tracer step and fast flow, synthetic numerics only
v=tangent(np.tile([120.,-40.,55.],(n,1)),r);q=(r[:,1]>0).astype(float)
u=state(mass,v,q); w,k=mesh.evolve(u,z,600,cfl=.35)
L=mesh.last_ledger
print(json.dumps({'purpose':'sharp mass/tracer step and fast tangent flow, synthetic not climate','steps':k,'min_density':float(w[:,0].min()),'q_range':[float((w[:,4]/w[:,0]).min()),float((w[:,4]/w[:,0]).max())],'mass_tracer_dry_rel_drift':((mesh.totals(w)-mesh.totals(u))/mesh.totals(u)).tolist(),'terrain_ledger_rel_closure':float(abs(L['absolute_axial_final']-L['absolute_axial_begin']-L['terrain_torque_integral_kg_m2_s'])/abs(L['absolute_axial_begin'])),'ledger':L},indent=2))
