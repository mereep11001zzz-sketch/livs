"""R04 vector-remap diagnostics on immutable R03 weights; not momentum/energy connection."""
import json,hashlib
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
P=Path(__file__).resolve().parent;R=P.parents[1]/'parallel-r03'
M={r['path']:r for r in json.loads((R/'PUBLICATION-MANIFEST.json').read_text())['files']}
checks=[];results=[]
def ck(k,b,v):checks.append(dict(name=k,passed=bool(b),observed=v));assert b,k
H,W=150,300; dz=2/H; dl=2*np.pi/W
zu=1-dz*np.arange(H);zl=zu-dz;l=-np.pi+dl*np.arange(W);r=l+dl
zc=(zu+zl)/2;lc=(l+r)/2
# analytic exact mean unit-radius vectors on target latitude-longitude cells
s=lambda z:.5*(z*np.sqrt(np.maximum(0,1-z*z))+np.arcsin(np.clip(z,-1,1)))
x=(s(zu)-s(zl))[:,None]/dz*(np.sin(r)-np.sin(l))[None,:]/dl
y=(s(zu)-s(zl))[:,None]/dz*(np.cos(l)-np.cos(r))[None,:]/dl
z=np.broadcast_to(zc[:,None],(H,W))
pm=np.stack([x,y,z],axis=-1).reshape(-1,3)
pc=np.stack([np.sqrt(1-z**2)*np.cos(lc)[None,:],np.sqrt(1-z**2)*np.sin(lc)[None,:],z],axis=-1).reshape(-1,3)
axis=np.array([.3,-.4,.5]);axis/=np.linalg.norm(axis)
U=25.
for lev in [2,3,4]:
 n=f'climate/area-lev{lev}-q16.npz';p=R/n;h=hashlib.sha256(p.read_bytes()).hexdigest();assert M[n]['sha256']==h
 with np.load(p) as d:
  Q=csr_matrix((d['weights'],d['indices'],d['indptr']),shape=tuple(d['shape']));sc=d['source_centers'];a=d['source_area_m2'];area=float(d['target_area_m2'])
 # artificial rotating vector tangent to each source center, with scalar mass-like weight.
 v=U*np.cross(axis,sc); m=2+sc@axis*.7
 source_v=v*m[:,None]
 # conservative global sum in Cartesian components before projection; normalized scale not net norm (which may be near zero).
 w=Q@source_v;target_m=Q@m;exact=U*np.cross(axis,pm)
 scale=np.sum(a*np.linalg.norm(source_v,axis=1))
 src=np.sum(source_v*a[:,None],axis=0)
 dst=np.sum(w,axis=0)*area
 cons=np.linalg.norm(src-dst)/scale
 proj=w-np.sum(w*pc,axis=1)[:,None]*pc
 diff=np.linalg.norm(np.sum(proj,axis=0)*area-src)/scale
 radial=np.max(abs(np.sum(proj*pc,axis=1)))
 raw_vel=Q@v;proj_vel=raw_vel-np.sum(raw_vel*pc,axis=1)[:,None]*pc
 rel=float(np.linalg.norm(raw_vel-exact)/np.linalg.norm(exact))
 relproj=float(np.linalg.norm(proj_vel-exact)/np.linalg.norm(exact))
 # independent kinetic-energy convexity: remapping velocity with mass weighting cannot generate extra KE
 source_e=float(np.sum(a*m*np.sum(v*v,axis=1)/2)); map_e=float(np.sum(np.sum(w*w,axis=1)/(2*target_m))*area)
 projected_e=float(np.sum(np.sum(proj*proj,axis=1)/(2*target_m))*area)
 mixed_e=float(np.sum(Q@(m*np.sum(v*v,axis=1)/2))*area)
 econs=abs(mixed_e-source_e)/source_e
 e_loss=(source_e-map_e)/source_e
 proj_loss=(map_e-projected_e)/source_e
 # local components as if bases were same (wrong) deliberately compare against analytic 3D.
 slon=np.arctan2(sc[:,1],sc[:,0]);se=np.stack([-np.sin(slon),np.cos(slon),np.zeros(len(sc))],axis=1);sn=np.cross(sc,se)
 elon=np.tile(lc,H);te=np.stack([-np.sin(elon),np.cos(elon),np.zeros(len(elon))],axis=1);tn=np.cross(pc,te)
 naive=(Q@np.sum(v*se,axis=1))[:,None]*te+(Q@np.sum(v*sn,axis=1))[:,None]*tn
 naive_rel=float(np.linalg.norm(naive-exact)/np.linalg.norm(exact))
 # Negative control delete biggest overlap, test nonconservation and local constant.
 bad=Q.copy();bad.data[np.argmax(bad.data)]=0
 ck(f'{lev} drop overlap',np.max(abs(np.asarray(bad.sum(1)).ravel()-1))>.1,float(np.max(abs(np.asarray(bad.sum(1)).ravel()-1))))
 ck(f'{lev} vector Cartesian conserve',cons<1e-10,float(cons))
 ck(f'{lev} energy scalar conserve',econs<1e-10,float(econs))
 ck(f'{lev} velocity tangent',radial<1e-9,float(radial))
 ck(f'{lev} nonnegative mix dissip',e_loss>=-1e-10,float(e_loss))
 ck(f'{lev} projection not energy creation',proj_loss>=-1e-10,float(proj_loss))
 ck(f'{lev} tangent does not prove Cartesian conserve',diff>1e-10,float(diff))
 ck(f'{lev} direct better than naive basis',rel<naive_rel,naive_rel)
 results.append(dict(level=lev,source_cells=len(sc),target_cells=len(pc),weight_sha256=h,cartesian_global_integral_residual=float(cons),tangent_projection_global_change=float(diff),velocity_l2_relative=rel,projected_velocity_l2_relative=relproj,naive_local_basis_l2_relative=naive_rel,energy_scalar_conserved_residual=econs,velocity_mixing_relative_energy_loss=e_loss,projection_extra_relative_energy_loss=proj_loss))
ck('convergence independent analytic field',results[2]['velocity_l2_relative']<results[1]['velocity_l2_relative']<results[0]['velocity_l2_relative'],[r['velocity_l2_relative'] for r in results])
out=dict(scope='candidate Cartesian moment, scalar KE, tangent projection; no physical momentum/enthalpy/land-sea coupling or actual weather',results=results,checks=checks,passed=len(checks),failed=0,actual_F06_rows=0,production_authorization=False)
(P/'VECTOR-BRIDGE.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(results,indent=2));print(len(checks),'PASS')
