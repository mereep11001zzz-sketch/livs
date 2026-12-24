"""Alternative to a shared angular gap: move in projected Z inside each globe chart.

The axial depth is solved on the original local ellipsoid at each point. The
1.0 diagnostic intentionally has no safety factor. No projection claim replaces
the geometric crossing and exposure tests.
"""
import numpy as np
from lid_motion import (eye,template,ramp,local,origin,DEFAULT,
                         design as angular_design,deform as angular_deform)

PROBES={'wider':{'up_mm':[-.07,-.48,-.97],'low_mm':[-.75,-.30,-.08]},
        'low_out':{'low_mm':[-.75,-.30,-.08]},'up_out':{'up_mm':[-.07,-.48,-.97]},
        'rim25':{'z_fraction':.25},'rim55':{'z_fraction':.55},
        'rim90':{'z_fraction':.90},'rim98':{'z_fraction':.98},
        'rim100':{'z_fraction':1.}}


def design(name):
    return PROBES[name] if name in PROBES else angular_design(name)


def map_eye(a,g,samples,f):
    if not 0.<=f<=1.:
        raise ValueError('Outside experimental Z sweep')
    pid,side,sign,c,r=g
    lo,hi=samples[0,0],samples[-1,0]
    keep=(a[:,0]>lo-.65)&(a[:,0]<hi+.65)&(abs(a[:,2]-c[2])<32.)&(abs(a[:,1]-c[1])<44.)
    ix=np.flatnonzero(keep)
    p=a[ix]
    x,front,z=local(g,p).T
    rho2=front*front+z*z
    rad=np.sqrt(x*x+rho2)
    low,high=[np.interp(p[:,0],samples[:,0],samples[:,i])-c[2] for i in (1,2)]
    gap=high-low
    assert (gap>0).all()
    # Full support across the open margin. Taper with the orbital chart,
    # not a fixed fraction of eye length. These are probe settings only.
    start,end=(1.24,1.76) if pid=='M01' else (1.46,1.98)
    weight=ramp(rad,end,start)*ramp(front,.025,.41)
    weight*=ramp(p[:,0],lo-.65,lo+.73)*ramp(p[:,0],hi+.65,hi-.73)
    z0=z*r[2]
    weight*=ramp(z0,low-9.,low-1.)*ramp(z0,high+10.,high+.8)
    target=low+.255*gap
    shift=(target-np.clip(z0,low,high))*f*weight
    z1=(z0+shift)/r[2]
    active=shift!=0.
    plane=rho2-z1*z1
    if (plane[active]<=0).any():
        raise ValueError('Outside local anterior chart')
    result=p[active].copy()
    result[:,1]=origin(g,x[active]*r[0],z1[active]*r[2])+r[1]*np.sqrt(plane[active])
    result[:,2]=c[2]+z1[active]*r[2]
    error=float(abs(np.linalg.norm(local(g,result),axis=1)-rad[active]).max()) if active.any() else 0.
    out=(result*.001).astype('<f4').astype(float)*1000
    return ix[active],out,error


def deform(v,pid,revision,settings,folder=DEFAULT):
    if 'z_fraction' not in settings:
        return angular_deform(v,pid,revision,settings,folder)
    if set(settings)!={'z_fraction'}:
        raise ValueError('Rim probe uses one explicit input')
    w=v.copy()
    checks={}
    for side in ('R','L'):
        g=eye(pid,side)
        samples=template(pid,revision,side,folder)
        ids,new,error=map_eye(v,g,samples,settings['z_fraction'])
        w[ids]=new
        lengths=np.linalg.norm(w[ids]-v[ids],axis=1)
        checks[side]=dict(support=len(ids),radial_error_before_f32=error,
            changed=int((lengths>0).sum()),
            max_displacement_mm=float(lengths.max()) if len(ids) else 0.)
    return w,checks
