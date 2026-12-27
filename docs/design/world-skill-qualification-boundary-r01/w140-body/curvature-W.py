"""Constrained smooth posterior field optimization against actual skin and synthetic named-support lower-bound.
No additive lobes, no shrink, no direct target on internal surfaces.
"""
import pathlib,json,numpy as np
from scipy.sparse import coo_matrix
from scipy.optimize import minimize
from scipy.interpolate import RectBivariateSpline
from scipy.ndimage import gaussian_filter
P=pathlib.Path(__file__).resolve().parent
# Read build definitions without executing U/V generation (they are frozen).
exec((P/'build.py').read_text().split('stats={}')[0])
s=sm['T_posterior_y_m']*1000
# Active posterior region includes the observed band; finite x/z chart only where outer ray defined.
bound=12*wm*medial
bound[(~np.isfinite(s))|(bound<1e-4)]=0
active=bound>0;ii=np.flatnonzero(active.ravel());lookup=np.full(s.size,-1,int);lookup[ii]=np.arange(len(ii))
# Second differences of final actual ray height, including fixed exterior neighbors. Add mixed curvature and correction first differences.
rows=[];cols=[];vals=[];base=[];weights=[]
def row(nodes,mul,w,offset=True):
 ids=[np.ravel_multi_index(q,s.shape) for q in nodes]
 if not any(lookup[j]>=0 for j in ids) or not all(np.isfinite(s.ravel()[j]) for j in ids):return
 r=len(base);b=0.
 for j,c in zip(ids,mul):
  if lookup[j]>=0:rows.append(r);cols.append(lookup[j]);vals.append(c*w)
  if offset:b+=c*s.ravel()[j]
 base.append(b*w)
for i in range(1,s.shape[0]-1):
 for j in range(1,s.shape[1]-1):
  row([(i-1,j),(i,j),(i+1,j)],[1,-2,1],.85)
  row([(i,j-1),(i,j),(i,j+1)],[1,-2,1],1.25)
  row([(i-1,j-1),(i-1,j+1),(i+1,j-1),(i+1,j+1)],[.25,-.25,-.25,.25],.7)
  row([(i,j),(i+1,j)],[-1,1],.20,False);row([(i,j),(i,j+1)],[-1,1],.20,False)
A=coo_matrix((vals,(rows,cols)),shape=(len(base),len(ii))).tocsr();base=np.array(base)
target=(np.minimum(gradual*.75, .009)*1000).ravel()[ii]
# Support gap is a soft penalty. No guarantee of closure because L invalid.
lam=.012;mu=.075
def fun(d):
 r=A@d+base;short=np.maximum(target-d,0)
 return .5*(r@r+lam*(d@d)+mu*(short@short)),A.T@r+lam*d-mu*short
hi=bound.ravel()[ii];result=minimize(fun,np.minimum(target,hi),jac=True,method='L-BFGS-B',bounds=list(zip(np.zeros(len(ii)),hi)),options={'maxiter':700,'ftol':1e-10,'gtol':1e-5})
delta=np.zeros(s.size);delta[ii]=result.x;delta=delta.reshape(s.shape)/1000
# smooth interpolation of optimized field to vertices, same explicit original mask/taper; correction nonnegative.
spl=RectBivariateSpline(xg,zg,delta,kx=3,ky=3);xx,yy,zz=v.T;mask=(np.abs(xx)<.163)&(zz>.750)&(zz<.970)&(yy>.025)
dy=np.where(mask,np.maximum(spl.ev(xx,zz),0)*smooth((yy-.025)/.045),0)
q=v.copy();q[:,1]+=dy
assert np.array_equal(q[~mask],v[~mask]) and np.array_equal(q[:,[0,2]],v[:,[0,2]])
r=topology(q,f);r.update({'converged':bool(result.success),'solver_message':str(result.message),'iterations':int(result.nit),'objective_before':float(fun(np.zeros(len(ii)))[0]),'objective_after':float(result.fun),'mask_active_columns':len(ii),'outside_mask_exact':True,'all_XZ_exact':True,'max_y_displacement_mm':float(dy.max()*1000),'changed_vertices':int(np.count_nonzero(np.any(q!=v,axis=1))),'method':'nonnegative curvature minimization in actual sampled posterior chart with C2 bound and soft support deficit constraint; no lobes, no inward displacement'})
np.savez_compressed(P/'candidate-W.npz',exterior_v=q,exterior_f=f,changed_indices=np.flatnonzero(mask),changed_y_m=q[mask,1],source_sha256='b08a64d79285f5d0d369a940229e4ce1e04c7dae2a554c946a15d5049247b5be')
np.savez_compressed(P/'W-field.npz',x_m=xg,z_m=zg,correction_m=delta)
(P/'W-results.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
