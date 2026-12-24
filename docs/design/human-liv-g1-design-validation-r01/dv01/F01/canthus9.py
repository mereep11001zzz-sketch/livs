"""F01 | Local bend relief at each exposed lateral canthus.
The triangles and the two static eye meshes stay unchanged. All units mm.
"""
import numpy as np
from scipy.optimize import minimize
from integration import normals
from planes import ocular
from field import gate


def local_shape(p,t,threshold=67.,amount=1.):
    x,y,z=p.T
    a=np.abs(x)
    index=np.flatnonzero((a>46.)&(a<72.)&(y>86.)&(y<128.)&(z>1567.)&(z<1594.))
    x,y,z=p[index].T
    a=np.abs(x)
    h=ocular(x,y,z)[5]
    u=a-np.where(x>0,56.55,58.88)
    v=y-np.where(x>0,110.63,107.60)
    w=z-np.where(x>0,1580.24,1581.09)
    k=gate(h,.87,1.97)*gate(np.abs(u),5.5,2.8)
    k*=gate(np.abs(v),6.95,3.34)*gate(np.abs(w),5.81,2.36)
    full=np.zeros(len(p));full[index]=k
    change=full>.002
    first=t[change[t].any(1)]
    ring=change.copy()
    ring[np.unique(first)]=True
    members,local=np.unique(t[ring[t].any(1)].ravel(),return_inverse=True)
    tri=local.reshape(-1,3)
    a,b,c=tri.T
    ref=p[members]
    n0,area0=normals(ref,tri)
    reduced=np.flatnonzero(change[members])
    # Interior edges only. Includes a complete stationary one-ring outside.
    e=np.stack((tri,tri[:,[1,2,0]]),2).reshape(-1,2)
    value=e.min(1)*np.int64(len(p))+e.max(1)
    order=np.argsort(value)
    pairs=np.flatnonzero(np.diff(value[order])==0)
    m,n=order[pairs]//3,order[pairs+1]//3
    r,s=e[order[pairs]].T
    length0=np.linalg.norm(ref[s]-ref[r],axis=1)
    gate_e=np.maximum(full[members[r]],full[members[s]])
    bend=np.cos(np.deg2rad(threshold))
    # Position regularization and soft constraints on in-plane distances.
    lam=(.096*full[members[reduced]])[:,None]
    def loss(vec):
        offsets=vec.reshape(-1,3)
        q=ref.copy()
        q[reduced]+=offsets*lam
        g=np.zeros_like(q)
        d=q[s]-q[r]
        length=np.linalg.norm(d,axis=1)
        t1=q[b]-q[a];t2=q[c]-q[a]
        raw=np.cross(t1,t2)
        area=np.maximum(np.linalg.norm(raw,axis=1),1.e-12)
        unit_n=raw/area[:,None]
        cos=(unit_n[m]*unit_n[n]).sum(1)
        rel=length/length0-1.
        edge=2.61
        E=.5*(offsets**2).sum()+.5*edge*(rel**2).sum()
        f=(edge*rel/(length0*length))[:,None]*d
        np.add.at(g,s,f)
        np.add.at(g,r,-f)
        # Keep the broad changes. Only an excessive angle gets the
        # stronger term. A softer penalty distributes the angular return.
        fold=np.maximum(0.,bend-cos)
        smooth=np.maximum(0.,.9-cos)
        W=amount*gate_e
        E+=.5*np.sum(W*(27.*fold**2+.63*smooth**2))
        grad=-(W*(27.*fold+.63*smooth))[:,None]
        dn=np.zeros_like(unit_n)
        np.add.at(dn,m,grad*unit_n[n])
        np.add.at(dn,n,grad*unit_n[m])
        tilt=np.minimum(0.,(unit_n*n0).sum(1)-.84)
        E+=.5*39.*(tilt**2).sum()
        dn+=39.*tilt[:,None]*n0
        dn=(dn-(dn*unit_n).sum(1)[:,None]*unit_n)/area[:,None]
        small=np.minimum(0.,area/area0-.83)
        E+=.5*33.*(small**2).sum()
        dn+=(33.*small/area0)[:,None]*unit_n
        db=np.cross(t2,dn)
        dc=np.cross(dn,t1)
        np.add.at(g,b,db)
        np.add.at(g,c,dc)
        np.add.at(g,a,-db-dc)
        return E,(g[reduced]*lam+offsets).ravel()
    init=np.zeros(3*len(reduced))
    energy,d0=loss(init)
    if not np.allclose((loss(-d0*1.e-8)[0]-loss(d0*1.e-8)[0])/(2.e-8),
                      -np.dot(d0,d0),rtol=1.e-5):
        raise ArithmeticError('Gradient check')
    sol=minimize(loss,init,jac=True,method='L-BFGS-B',
                 options=dict(maxiter=290,ftol=1.e-11,gtol=1.e-7,maxls=30))
    print('initial',round(energy,4), 'final',round(sol.fun,4),sol.nit,sol.message)
    if not sol.success:
        raise ArithmeticError('The localized bend optimization did not converge')
    d=sol.x.reshape(-1,3)*lam
    k=np.linalg.norm(d,axis=1)>1.e-5
    return members[reduced][k],d[k]
