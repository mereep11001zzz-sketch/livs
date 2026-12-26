"""Additional independently chosen pressure-balanced contact test of W126 moist solver.
Imports implementation only to execute; mass, phase reconstruction, pressure, errors computed from archives separately.
"""
from pathlib import Path
from hashlib import sha256
import sys,json,numpy as np
HERE=Path(__file__).parent; FLOW=HERE.parent/'w126-moist-flow'
sys.path.insert(0,str(FLOW));import flow
sys.path.insert(0,str(HERE.parent/'w125-moist'));import moist
A=flow.refs(nz=8,nx=32,dx=50.,dz=100.)
x,z=np.meshgrid((np.arange(A['nx'])+.5)*A['dx'],A['zc'])
M=np.broadcast_to(A['rc'][:,None],x.shape); p=np.broadcast_to(A['pc_readback'][:,None],x.shape)
f=np.where((x>=400)&(x<1200),.012,.002); q=f/.02

def independent(U):
 m,mx,mz,E,Q,W=np.moveaxis(U,-1,0);d=m-W; K=(mx*mx+mz*mz)/(2*m);PE=m*9.81*z;internal=E-K-PE-d*moist.CVD*moist.T0
 adj=moist.equilibrium(d,W,internal)
 return adj,{'mass':m.sum()*A['dx']*A['dz'],'water':W.sum()*A['dx']*A['dz'],'dry':d.sum()*A['dx']*A['dz'],'energy':E.sum()*A['dx']*A['dz'],'tag':Q.sum()*A['dx']*A['dz']}
R={};fields={}
for name,vx,duration in [('rest',0.,2.),('advect',10.,5.)]:
 U=flow.init_from_pressure(M,vx,0.,p,q,f,z); U0=U.copy();t=0.;it=0;wall=0.
 while t<duration-1e-12:
  dt=min(flow.maxdt(U,A),duration-t);U,L=flow.step(U,A,dt);t+=dt;it+=1;wall=max(wall,float(np.max(abs(L['Fz'][[0,-1]][...,[0,1,3,4,5]]))))
 adj0,t0=independent(U0);adj,t1=independent(U);
 totals={k:abs(t1[k]-t0[k])/max(1.,abs(t0[k])) for k in t0};drift=np.max(abs(adj['p']-adj0['p'])); vxerr=max(abs(U[...,1]/U[...,0]-vx).flat);werr=max(abs(U[...,2]/U[...,0]).flat)
 R[name]={'duration_s':t,'steps':it,'totals_relative_residual':totals,'wall_flux_abs':wall,'pressure_error_Pa':float(drift),'ux_error_mps':float(vxerr),'uz_error_mps':float(werr),'positive':bool((U[...,0]>U[...,5]).all() and (U[...,5]>=0).all()),'water_flux_donor_range': [float((U[...,5]/U[...,0]).min()),float((U[...,5]/U[...,0]).max())],'initial_total_water':t0['water'],'final_total_water':t1['water'],'max_condensate_kg_m3':float((adj['l']+adj['i']).max())}
 R[name]['conservation_pass']=max(totals.values())<1e-12 and R[name]['positive'] and wall==0.
 R[name]['pressure_balance_diagnostic_only']=True
 fields[name+'_initial']=U0;fields[name+'_final']=U
np.savez_compressed(HERE/'flow-contact-traces.npz',**fields,z=z,p=p)
report={'source_sha256':sha256((FLOW/'flow.py').read_bytes()).hexdigest(),'geometry':{'nx':32,'nz':8,'dx_m':50.,'dz_m':100.},'cases':R,'warning':'Pressure equilibrium errors in moving composition contacts are diagnostic; frozen acoustic HLLC not an exact multispecies Riemann solver. Closed system but no external rainfall.'}
(HERE/'flow-contact-audit.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,indent=2))
