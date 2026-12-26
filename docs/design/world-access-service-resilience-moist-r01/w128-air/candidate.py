"""Contact-compression sensitivity: standard Superbee-limited water-fraction slope.
Only fraction reconstruction is changed; same mass/energy/Riemann fluxes,
no EOS modifications, no clipping, and fallback whole donor step.
Not a pressure-equilibrium-preserving multifluid solution."""
import numpy as np
import solver as s,flow as F
def sb(a,b):
    return np.where(a*b>0,np.sign(a)*np.maximum(np.minimum(2*abs(a),abs(b)),np.minimum(abs(a),2*abs(b))),0.)
def superfaces(U,a,order=2):
    L,R,lo,hi,d=s.orig_faces(U,a,order)
    if order!=2:return L,R,lo,hi,d
    f=d['f']; sx=sb(f-np.roll(f,1,axis=1),np.roll(f,-1,axis=1)-f)
    pad=np.pad(f,((1,1),(0,0)),mode='edge');sz=sb(f-pad[:-2],pad[2:]-f)
    L[5]=f+.5*sx;R[5]=np.roll(f-.5*sx,-1,1)
    lo[5,1:]=f+.5*sz;hi[5,:-1]=f-.5*sz
    lo[5,0]=hi[5,0];hi[5,-1]=lo[5,-1]
    for q in (L,R,lo,hi):
        if np.any(q[5]<0) or np.any(q[5]>=1):raise ValueError('nonphysical fraction')
    return L,R,lo,hi,d
