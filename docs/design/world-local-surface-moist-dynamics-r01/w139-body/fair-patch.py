"""Alternative freeform local variational fairing over whole crotch saddle, no rectangular cut.
Old O topology preserved; smooth support mask with fixed outside source and explicit lower crotch/inner-leg conditions.
"""
import numpy as np,pathlib,json,runpy
from scipy.sparse import coo_matrix,diags,eye
from scipy.sparse.linalg import spsolve
P=pathlib.Path(__file__).resolve().parent
env=runpy.run_path(str(P/'build.py'),run_name='fair_import');topo=env['topo'];oldv=env['oldv'];oldf=env['oldf']
v=oldv.copy();f=oldf
edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
a,b=edges.T;n=len(v)
A=coo_matrix((np.ones(len(a)*2),(np.r_[a,b],np.r_[b,a])),shape=(n,n)).tocsr();deg=np.asarray(A.sum(1)).ravel()
L=eye(n,format='csr')-diags(1/np.maximum(deg,1))@A
def smoother(t):
 t=np.clip(t,0,1);return t*t*t*(t*(6*t-15)+10)
# Support over the entire central saddle (z750–935), fading to zero over 25mm; untouched lateral large planes outside |x|<85mm.
x,y,z=v.T
w=smoother((.085-abs(x))/.040)*smoother((z-.750)/.055)*smoother((.935-z)/.040)
active=w>1e-8;idx=np.flatnonzero(active);fixed=np.flatnonzero(~active)
# Minimum squared discrete curvature with spatial data fidelity. Strong original fidelity near inner lower thigh and unchanged cut fringe.
# Keep lower inner leg medial gap and crotch low point rather than pulling toward opposing leg.
constraint=(abs(x)<.020)&(z<.804)
fidelity=.00002+(.018*(1-w[idx])**4)+(.025*constraint[idx])
# scalar curvature smoothing on all XYZ, solve simultaneously, with fixed boundary exactly.
LL=L[:,idx];rhs=-L[:,fixed]@v[fixed]
mat=LL.T@LL+diags(fidelity)
q=np.column_stack([spsolve(mat,LL.T@rhs[:,j]+fidelity*v[idx,j]) for j in range(3)])
u=v.copy();u[idx]=q
# Candidate T: preserve sagittal source crotch saddle lower points and inner thigh separation by high-fidelity weights, not prescribed exact old heights.
# Explicit posterior localized shallow depression (not full ring), smoothly tapered and only where posterior CAD surface exists.
post=np.clip((y-.075)/.045,0,1);win=w*np.exp(-(x/.030)**4)*np.exp(-((z-.842)/.012)**2)*post
u[:,1]-=.0018*win
# all outside mask unchanged exactly
assert np.array_equal(u[~active],v[~active])
r=topo(u,f);r.update({'changed_vertices':int(np.count_nonzero(np.any(u!=v,axis=1))),'active_vertices':len(idx),'fixed_vertices':len(fixed),'max_displacement_mm':float(np.linalg.norm(u-v,axis=1).max()*1000),'outside_mask_exact':True,'method':'intrinsic sparse minimum squared curvature over nonrectangular smooth saddle mask; no ring or height interpolation; original lower medial fidelity and posterior-only tapered local support term'})
np.savez_compressed(P/'candidate-T.npz',exterior_v=u,exterior_f=f,source_v_count=len(v),source_sha256=env['hashlib'].sha256(env['S'].read_bytes()).hexdigest(),changed_indices=idx)
(P/'T-results.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
