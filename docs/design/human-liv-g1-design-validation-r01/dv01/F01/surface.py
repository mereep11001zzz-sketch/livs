"""F01 | Material assignment and ocular reference shells."""
import numpy as np
from portrait import EX, EY, EYE_Z, RX, RY, RZ, lens, aperture, brow, lips, eye_uv
from field import volume
from portrait import lower_plane, lash_curve, HEAD_ADVANCE


def globe(side):
    # The analytic globe and the orbit share a local frame.
    nu = 144
    theta = np.arange(nu)*2*np.pi/nu
    radius = np.r_[np.linspace(.51,4.41,8),np.linspace(4.91,8.25,8),8.85,9.41]
    x0, z0 = 1.67, .40
    u = (x0+radius[:,None]*np.cos(theta))/RX
    v = (z0+radius[:,None]*np.sin(theta))/RZ
    w = np.sqrt(1.-u*u-v*v)
    a = np.arccos(w[-1])
    b = np.arctan2(v[-1],u[-1])
    f = a + (np.pi-a)*np.linspace(0.,1.,77)[1:-1,None]
    u = np.vstack((u,np.cos(b)*np.sin(f)))
    v = np.vstack((v,np.sin(b)*np.sin(f)))
    w = np.vstack((w,np.cos(f)))
    nv = len(u)
    x, z, depth = [np.r_[a, ar.ravel(), b] for ar, a, b in
                   ((u*RX,x0,0),(v*RZ,z0,0),(w,np.sqrt(1.-(x0/RX)**2-(z0/RZ)**2),-1))]
    p = np.stack((side*(EX+.36*(side<0)+x), EY+HEAD_ADVANCE+RY*depth-.301*x+lens(x,z),
                  EYE_Z+.21*(side<0)+z),axis=1)
    q = np.arange(nu*nv).reshape(nv,nu)+1
    u = np.roll(q,-1,axis=1)
    t = np.vstack((np.stack((q[:-1],u[:-1],q[1:]),axis=-1).reshape(-1,3),
                   np.stack((u[:-1],u[1:],q[1:]),axis=-1).reshape(-1,3),
                   np.stack((np.zeros(nu,int),u[0],q[0]),axis=1),
                   np.stack((np.full(nu,len(p)-1),q[-1],u[-1]),axis=1)))
    if volume(p,t)<0:
        t = t[:,::-1]
    # Material indices 4–7 on the same closed geometry, with a limbal rim.
    x, z = x[t].mean(axis=1), z[t].mean(axis=1)
    r = np.hypot(x-x0,z-z0)
    m = np.select([depth[t].mean(axis=1)<0, r<4.41, r<8.25, r<9.41], [4,7,5,6], 4)
    return p, t, m


def face_finish(p,t):
    ids = np.flatnonzero((p[t[:,0],2]>1495)&(p[t[:,0],2]<1615)&(p[t[:,0],1]>75.))
    x,y,z = p[t[ids]].mean(axis=1).T
    y -= HEAD_ADVANCE
    xx, zz = lower_plane(x,z)
    r,c,up,low = lips(xx,zz)
    u,v = eye_uv(x,z)
    hi, lo, h = aperture(u,np.sign(x))
    lid = (h>.04)&(h<1.01)&(v-hi<1.27+1.04*h**2)&(v-hi>-.38)
    margin = lash_curve(u,np.sign(x))
    lid |= (h>.75)&(h<1.2)&(np.abs(v-margin)<1.43)&(y>94.1)
    # The outer lower wetline turns gently into the upper eyelid.
    lid |= (h>.732)&(h<1.01)&(lo-v>-.19)&(lo-v<.63*(h-.73)/.27)
    mouth = (r<1)&(zz>low)&(zz<up)
    m = np.zeros(len(t),np.int32)
    m[ids] = np.select([brow(x,z)<0,lid, mouth&(np.abs(zz-c)<.48), mouth],
                       [1,2,2,3],0)
    return m


def package(path,p,t,frame2=None,clothes=None):
    data = dict(Body=p,Body_T=t,Body_M=face_finish(p,t))
    if frame2 is not None:
        data['Body_A'] = frame2
    for side, suffix in [(1,'R'),(-1,'L')]:
        name = 'Eye.'+suffix
        data[name],data[name+'_T'],data[name+'_M'] = globe(side)
    for name, pack in (clothes or {}).items():
        data[name], data[name+'_T'], data[name+'_M'], data[name+'_A'] = pack
    for key in tuple(data):
        if key.endswith('_T'):
            check_edges(data[key],key[:-2])
    np.savez(path,**data)


def check_edges(t,name):
    # Every oriented half-edge has exactly one oppositely directed mate.
    forward = np.concatenate(t.T).astype(np.int64)
    reverse = np.roll(forward,-len(t))
    key = int(t.max())+1
    edges = np.sort(forward*key+reverse)
    if (np.any(edges[1:]==edges[:-1]) or
            not np.array_equal(edges,np.sort(reverse*key+forward))):
        raise RuntimeError('Open edge, duplicate or winding error in '+name)
