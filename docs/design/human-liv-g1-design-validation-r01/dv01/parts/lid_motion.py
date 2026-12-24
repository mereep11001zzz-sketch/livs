"""H02 diagnostic deformations only. No changes to the two neutral source files.

E07 heights and a transient E31 probe are relative to the actual open section
of this subject, in local globe coordinates. No contact or rig is assumed.
"""
from pathlib import Path
import csv
import numpy as np

ROOT=Path(__file__).resolve().parent
DEFAULT=ROOT/'h02'


def ramp(x,a,b):
    x=np.clip((x-a)/(b-a),0.,1.)
    return x*x*(3.-2.*x)


def eye(pid,side):
    # Parameters in the two independently authored portrait modules. Verify
    # each description on the archived globe vertices before using it.
    assert side in ('R','L') and pid in ('M01','F01')
    k=1. if side=='R' else -1.
    if pid=='M01':
        center=np.array([k*35.9,68.+k*.12+19.+32.,1691.+k*.16])
        radii=np.array([25.25,15.10,15.60])
    else:
        center=np.array([k*(33.35+.36*(k<0)),89.53+16.82,1579.+.21*(k<0)])
        radii=np.array([27.36,12.7,17.8])
    return pid,side,k,center,radii


def origin(globe,dx,dz):
    pid,side,k,c,r=globe
    if pid=='M01':
        return c[1]-.261*dx
    # F01 has a curved front, shifted pupil and nonplanar lens.
    x0,z0=1.67,.40
    u=dx-x0
    v=dz-z0
    offset=-.301*x0+.94*np.exp(-(x0/7.66)**2-(z0/7.86)**2)-1.14
    axial=np.sqrt(1.-(x0/r[0])**2-(z0/r[2])**2)
    tilt=(r[1]/axial)*(u*x0/r[0]**2+v*z0/r[2]**2)
    lens=1.14*np.exp(-(u/7.55)**2-(v/8.42)**2)
    return c[1]+offset+tilt-.0147*np.maximum(0.,u-1.)**2+1.94*ramp(u,-5.,-20.)+lens


def local(globe,p):
    pid,side,k,c,r=globe
    x=(p[:,0]-c[0])*k
    z=p[:,2]-c[2]
    y=p[:,1]-origin(globe,x,z)
    return np.c_[x,y,z]/r


def template(pid,revision,side,folder=DEFAULT):
    with open(folder/(pid+'-sweep.csv'),encoding='utf8') as f:
        values=[r for r in csv.DictReader(f) if r['revision']==revision and r['side']==side and r['intervals']=='1']
    v=np.array([[float(r[k]) for k in ('x_mm','bottom_z_mm','top_z_mm')] for r in values])
    assert len(v)>8 and (np.diff(v[:,0])>0).all()
    return v


def check_basis(globe,mesh):
    # Roundoff from storing Blender vertices in meters is amplified by
    # normalisation. The test only identifies the analytic support used here.
    err=np.abs(np.linalg.norm(local(globe,mesh),axis=1)-1)
    if not np.isfinite(err).all() or err.max()>2e-5:
        raise ValueError('Globe frame does not match the evaluated vertices')
    return float(err.max())


def design(name):
    return {
        'rest':{},
        'lower':{'low_mm':[.75,.30,.08]},
        'upper':{'up_mm':[.07,.48,.97]},
        'raised':{'low_mm':[.75,.30,.08],'up_mm':[.07,.48,.97]},
        'right':{'low_mm':[.75,.30,.08],'up_mm':[.07,.48,.97],'sides':['R']},
        'left':{'low_mm':[.75,.30,.08],'up_mm':[.07,.48,.97],'sides':['L']},
        'partial25':{'closure':.25},
        'partial55':{'closure':.55},
        'partial78':{'closure':.78},
        'partial90':{'closure':.9},
        'close_test':{'closure':1.0},
        'combined':{'closure':.55,'low_mm':[.75,.30,.08],'up_mm':[.07,.48,.97]},
    }[name]


def curve(t,values):
    # C1 between control knots, with the initial asymmetric canthi retained.
    a,b,c=values
    return a+(b-a)*ramp(t,.2,.5)+(c-b)*ramp(t,.5,.8)


def trial(v,globe,opening,closure=0.,low_mm=(0.,0.,0.),up_mm=(0.,0.,0.),sides=('R','L')):
    vals=np.r_[closure,low_mm,up_mm]
    if (vals.shape!=(7,) or not np.isfinite(vals).all() or not 0.<=closure<=1.
        or set(sides)-{'R','L'} or not sides or max(abs(vals[1:]))>2.):
        raise ValueError('Outside this diagnostic experiment')
    pid,side,k,c,r=globe
    if side not in sides or not vals.any():
        return np.empty(0,int),np.empty((0,3)),0.
    first,last=opening[0,0],opening[-1,0]
    active=(v[:,0]>first)&(v[:,0]<last)&(abs(v[:,2]-c[2])<32.)&(abs(v[:,1]-c[1])<44.)
    ids=np.flatnonzero(active)
    a=v[ids]
    q=local(globe,a)
    x,y,z=q.T
    rho=np.hypot(y,z)
    radius=np.linalg.norm(q,axis=1)
    theta=np.arctan2(z,y)
    left,right=(first,last) if k>0 else (last,first)
    frac=(a[:,0]-left)/(right-left)
    # The interior of the orbital cavity and the visible lid move together.
    # A radial fade prevents the brows, bridge and cheek from following the
    # entire angle. No hidden clamp is applied to the two sides independently.
    fade=ramp(radius,1.74,1.22)*ramp(frac,0.,.16)*ramp(frac,1.,.84)
    limits=[]
    for h in (1,2):
        zv=(np.interp(a[:,0],opening[:,0],opening[:,h])-c[2])/r[2]
        nominal_front=np.sqrt(np.maximum(1.-x*x-zv*zv,.01))+1.55/r[1]
        limits.append(np.arctan2(zv,nominal_front))
    low,high=limits
    span=high-low
    assert np.min(span)>0
    # E07 relative target offsets in projected mm, converted to local angles.
    # They are command displacements, not an assertion about achieved width.
    length=np.maximum(.48,np.hypot(y,z))
    tangent=np.maximum(.33,np.cos(high))*r[2]*length
    lift=curve(frac,low_mm)/(np.maximum(.33,np.cos(low))*r[2]*length)
    drop=curve(frac,up_mm)/tangent
    # Linear through the opening and easing out into existing folds. The blink
    # combines with the neutral offsets only over the remaining angular span.
    t=np.clip((theta-low)/span,0.,1.)
    remain=span-drop-lift
    if np.any((fade>.9)&(remain<=0)):
        raise ValueError('Inconsistent open-state controls')
    move=(1.-t)*lift-t*drop+(.24-t)*closure*remain
    weight=ramp(theta,low-.94,low)*ramp(theta,high+1.04,high)*fade
    change=weight*move
    use=change!=0.
    y1=rho*np.cos(theta+change)
    z1=rho*np.sin(theta+change)
    res=a.copy()
    res[:,2]=c[2]+z1*r[2]
    res[:,1]=origin(globe,x*r[0],z1*r[2])+y1*r[1]
    exact=float(abs(np.linalg.norm(local(globe,res[use]),axis=1)-radius[use]).max()) if use.any() else 0.
    # The physical study is evaluated as single-precision metre coordinates.
    out=(res[use]*.001).astype('<f4').astype(float)*1000
    return ids[use],out,exact


def deform(v,pid,revision,settings,folder=DEFAULT):
    w=v.copy()
    checks={}
    for side in ('R','L'):
        g=eye(pid,side)
        samples=template(pid,revision,side,folder)
        ids,new,error=trial(v,g,samples,**settings)
        w[ids]=new
        checks[side]=dict(support=len(ids),radial_error_before_f32=error,
            changed=int((np.linalg.norm(w[ids]-v[ids],axis=1)>0).sum()),
            max_displacement_mm=float(np.linalg.norm(w[ids]-v[ids],axis=1).max()) if len(ids) else 0.)
    return w,checks
