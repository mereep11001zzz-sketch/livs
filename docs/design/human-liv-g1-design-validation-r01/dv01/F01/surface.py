"""F01 | Material assignment and ocular reference shells."""
import numpy as np
from portrait import EX, EYE_Z, RX, RY, RZ, plane, lens, aperture, brow, lips, eye_uv
from portrait import PUPIL_U, PUPIL_V
from field import volume, gate
from supports import taper
from portrait import lower_plane, lash_curve, HEAD_ADVANCE


def globe(side):
    # The analytic globe and the orbit share a local frame.
    nu = 144
    theta = np.arange(nu)*2*np.pi/nu
    radius = np.r_[np.linspace(.50,4.04,8),np.linspace(4.53,7.91,8),8.43,8.92]
    x0, z0 = PUPIL_U, PUPIL_V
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
    p = np.stack((side*(EX+.36*(side<0)+x), plane(x,z)+HEAD_ADVANCE+RY*depth+lens(x,z),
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
    m = np.select([depth[t].mean(axis=1)<0, r<4.04, r<7.91, r<8.92], [4,7,5,6], 4)
    return p, t, m


def face_tones(p):
    # Continuous boundaries only for existing neutral materials. These are
    # reflectance values, independent of lighting and camera position.
    value = np.full(len(p),.44,np.float32)
    ids = np.flatnonzero((p[:,2]>1494)&(p[:,2]<1616)&(p[:,1]>73.))
    x,y,z = p[ids].T
    y -= HEAD_ADVANCE
    u,v = eye_uv(x,z)
    hi,lo,h = aperture(u,np.sign(x))
    up = gate(h,.004,.037)*gate(h,1.031,.986)
    up *= gate(v-hi,-.66,-.18)*gate(v-hi,1.76+.49*h*h,.75+.49*h*h)
    wing = gate(h,.694,.81)*gate(h,1.125,1.089)*gate(y,73.,81.)
    width = .19 + .99*gate(h,1.115,.923)
    wing *= gate(np.abs(v-lash_curve(u,np.sign(x))),width+.42,width-.36)
    wet = gate(h,.441,.972)*gate(h,1.033,.995)
    wet *= gate(lo-v,-.59,-.18)*gate(lo-v,1.03,.17)
    tone = .44 + (.029-.44)*np.maximum(np.maximum(up,wing),wet)
    tone += (.057-tone)*gate(brow(x,z),.58,-.59)
    xx,zz = lower_plane(x,z)
    r,c,high,low = lips(xx,zz)
    lip = gate(r,1.032,.924)*gate(zz-low,-.94,1.14)*gate(high-zz,-.83,1.04)
    tone += (.259-tone)*lip
    contact = gate(r,1.028,.937)*gate(np.abs(zz-c),.822,.18)
    tone += (.029-tone)*contact
    value[ids] = tone
    return value


def transition(m,tone,t):
    # Keep constant regions editable through their original material slots.
    indices = np.flatnonzero(np.ptp(tone[t],axis=1)>.0001)
    m[indices] = 10
    return m


def face_finish(p,t):
    ids = np.flatnonzero((p[t[:,0],2]>1495)&(p[t[:,0],2]<1615)&(p[t[:,0],1]>75.))
    x,y,z = p[t[ids]].mean(axis=1).T
    y -= HEAD_ADVANCE
    xx, zz = lower_plane(x,z)
    r,c,up,low = lips(xx,zz)
    u,v = eye_uv(x,z)
    hi, lo, h = aperture(u,np.sign(x))
    lid = (h>.018)&(h<1.01)&(v-hi<1.21+.49*h**2)&(v-hi>-.41)
    margin = lash_curve(u,np.sign(x))
    wing_width = .19 + .99*gate(h,1.115,.923)
    lid |= (h>.75)&(h<1.107)&(np.abs(v-margin)<wing_width)&(y>81.)
    # The outer lower wetline turns gently into the upper eyelid.
    lid |= (h>.732)&(h<1.01)&(lo-v>-.19)&(lo-v<.63*(h-.73)/.27)
    mouth = (r<1)&(zz>low)&(zz<up)
    m = np.zeros(len(t),np.int32)
    m[ids] = np.select([brow(x,z)<0,lid, mouth&(np.abs(zz-c)<.41), mouth],
                       [1,2,2,3],0)
    return m


def package(path,p,t,frame2,clothes,rest):
    # Carry the original material locations with the local supports.
    # Keep the dark margin on the anterior edge of the medial eyelid.
    base = face_tones(rest)
    tone = taper(rest,base)
    indices = transition(face_finish(rest,t),base,t)
    indices[(tone!=base)[t].any(axis=1)] = 10
    data = dict(Body=p,Body_T=t,Body_M=indices,Body_G=tone)
    if frame2 is not None:
        data['Body_A'] = frame2
    for side, suffix in [(1,'R'),(-1,'L')]:
        name = 'Eye.'+suffix
        data[name],data[name+'_T'],data[name+'_M'] = globe(side)
    for name, pack in (clothes or {}).items():
        data[name], data[name+'_T'], data[name+'_M'], data[name+'_A'], tone = pack
        data[name+'_G'] = tone
        transition(data[name+'_M'],tone,data[name+'_T'])
    for key in tuple(data):
        if key.endswith('_T'):
            check_edges(data[key],key[:-2])
    if path is not None:
        np.savez_compressed(path,**data)
    return data


def check_edges(t,name):
    # Every oriented half-edge has exactly one oppositely directed mate.
    forward = np.concatenate(t.T).astype(np.int64)
    reverse = np.roll(forward,-len(t))
    key = int(t.max())+1
    edges = np.sort(forward*key+reverse)
    if (np.any(edges[1:]==edges[:-1]) or
            not np.array_equal(edges,np.sort(reverse*key+forward))):
        raise RuntimeError('Open edge, duplicate or winding error in '+name)
