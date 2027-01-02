"""Independent high-frequency diagnostics. No filter is used in physical RHS."""
import numpy as np
def split(M,x):
 A=M.A;L=M.L;d=M.m['D'];r=np.asarray(x);assert r.shape==(len(A),)
 # Graph Dirichlet form: dimensionless mean mesh area * gradient energy / variance.
 center=r-np.dot(A,r)/A.sum();delta=center[M.a]-center[M.b]
 e=float(np.dot(A,center**2));grad=float(np.sum((L/d)*delta**2))
 # Weighted neighbour smoothing is diagnostic only; graph norm change does
 # not imply physical convergence or serve as replacement PV estimator.
 w=L/d;num=np.bincount(M.a,weights=w*center[M.b],minlength=len(A))+np.bincount(M.b,weights=w*center[M.a],minlength=len(A))
 den=np.bincount(M.a,weights=w,minlength=len(A))+np.bincount(M.b,weights=w,minlength=len(A))
 hi=center-num/den
 return dict(rms=float(np.sqrt(e/A.sum())),mesh_scaled_dirichlet=float(grad*np.mean(A)/max(e,1e-300)),neighbor_residual_fraction=float(np.sqrt(np.dot(A,hi*hi)/max(e,1e-300))))
def evolved(M,h,u):
 he,ue,_,pve=M.ref1[:4];zi=pve*he-M.f
 raw0=M.raw_vert(ue);proj0=M.vert(ue)
 rawd=M.raw_vert(u-ue);projd=M.vert(u-ue)
 return {k:split(M,v) for k,v in {'reference_z':zi,'raw_exact_error':raw0-zi,'projected_exact_error':proj0-zi,'projection_exact_difference':proj0-raw0,'raw_evolved_velocity_error':rawd,'projected_evolved_velocity_error':projd,'projection_evolved_difference':projd-rawd,'total_pv_error':(M.vert(u)+M.f)/h-pve}.items()}
