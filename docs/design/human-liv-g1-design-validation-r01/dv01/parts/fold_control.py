"""H02, neutral R09. Relative control of a measured ridge and valley above a fixed free margin.

The tested offsets are examples, never human ranges. A geometric hollow does
not establish the existence or the visible width of a crease in the artwork.
"""
import csv
from pathlib import Path
import numpy as np
from lid_motion import eye, local, template, ramp

# Three locations in each eye's own medial-to-lateral chart. Positive Z points
# upward. Depth is a separate anterior displacement between ridge and brow.
narrow=[-.78,-1.04,-.86]
PROBES={
    'rest':{},
    'inner':{'z_mm':[.85,0.,0.]},
    'middle':{'z_mm':[0.,.85,0.]},
    'outer':{'z_mm':[0.,0.,.85]},
    'right':{'z_mm':narrow,'sides':['R']},
    'left':{'z_mm':narrow,'sides':['L']},
    'narrow':{'z_mm':narrow},
    'broad':{'z_mm':[-q for q in narrow]},
    'depth':{'fill_mm':[1.03,1.42,1.15]},
    'blend':{'z_mm':narrow,'fill_mm':[1.03,1.42,1.15]},
}
# A/B and combined hypotheses only. Unilateral and isolated knots are section
# tests. Keep renderings of the neutral, extremes, fill alone and combination.
VIEWS={k:('eyes','eye_q','art_head') for k in ['rest','narrow','broad','depth','blend']}


def design(name):
    return PROBES[name]


def controls(p):
    if not set(p)<=set(('z_mm','fill_mm','sides')):
        raise ValueError('Unexpected field')
    sides=p.get('sides',['R','L'])
    if not sides or len(sides)!=len(set(sides)) or not set(sides)<=set(('R','L')):
        raise ValueError('Invalid side selection')
    fields=[]
    for key,limit in [('z_mm',1.1),('fill_mm',1.5)]:
        v=np.asarray(p.get(key,[0.]*3),dtype=float)
        if v.shape!=(3,) or not np.isfinite(v).all() or max(abs(v))>limit:
            raise ValueError('Outside the probe')
        fields.append(v)
    return sides,*fields


def read(root,pid,side):
    def take(file,key):
        with (root/file).open() as f:
            data={r[key]:r for r in csv.DictReader(f) if r['person']==pid and r['side']==side}
        return [data[i] for i in ('inner','middle','outer')]
    s=take(pid+'-sample.csv','position')
    t=take('fold-candidates.csv','station')
    x=np.array([abs(float(q['x_mm'])) for q in s])
    val=np.array([float(q['projected_delta_z_mm']) for q in t])
    assert np.diff(x).min()>10 and val.min()>3.9 and val.max()<8.5
    return x,val


def field(x,j,v):
    # C1 Hermite joins, no oscillation outside the three controls.
    return v[0]+(v[1]-v[0])*ramp(x,j[0],j[1])+(v[2]-v[1])*ramp(x,j[1],j[2])


def deform(v,pid,rev,p,base):
    assert rev=='r09'
    sides,z,depth=controls(p)
    w=v.copy()
    report={}
    for side in sides:
        g=eye(pid,side)
        s=template(pid,rev,side,base)
        j,rise=read(base,pid,side)
        low=s[:,0].min()
        high=s[:,0].max()
        idx=np.flatnonzero((v[:,0]>low)&(v[:,0]<high)&(v[:,1]>g[3][1]-12.)&
                           (abs(v[:,2]-g[3][2])<26.))
        q=v[idx]
        x=np.abs(q[:,0])
        # h measures Z *above* the actual neutral eye opening, never from
        # a projected landmark. No smoothing of the underlying opening.
        h=q[:,2]-np.interp(q[:,0],s[:,0],s[:,2])
        arc=field(x,j,rise)
        b=local(g,q)
        rho=np.linalg.norm(b,axis=1)
        first,last=np.min(abs(s[:,0])),np.max(abs(s[:,0]))
        taper=ramp(x,first+.9,j[0])*ramp(x,last-1.2,j[-1])
        # Preserve the socket interior and confine edits to the upper skin.
        bound=taper*ramp(b[:,1],.1,.47)*ramp(rho,1.036,1.148)
        bound*=ramp(h,.77,1.92)*ramp(h,arc+6.0,arc+1.1)
        dz=field(x,j,z)*bound*ramp(h,1.1,arc-.63)
        dy=field(x,j,depth)*bound*np.exp(-((h-arc)/2.5)**2)
        moved=(dz!=0.)|(dy!=0.)
        y=q[moved,1:]+np.c_[dy[moved],dz[moved]]
        w[idx[moved],1:]=(.001*y).astype('<f4').astype(float)*1000.
        length=np.linalg.norm(w[idx]-v[idx],axis=1)
        changed=length>0.
        report[side]=dict(changed=int(changed.sum()),max_displacement_mm=float(length.max()),
                          min_above_opening_mm=float(h[changed].min()) if changed.any() else None,
                          min_normalized_radius=float(rho[changed].min()) if changed.any() else None,
                          station_X_abs_mm=list(j),neutral_valley_offset_mm=list(rise))
    return w,report


def properties(v,pid,rev,base):
    bad=[{'sides':[]},{'sides':['R','R']},{'sides':['X']},{'z_mm':[0,0,2]},
         {'fill_mm':[np.nan,0,0]},{'fill_mm':[0,0]},{'angle':1}]
    for p in bad:
        try:controls(p)
        except ValueError:continue
        raise AssertionError(p)
    def at(src,name):
        return deform(src,pid,rev,design(name),base)[0]
    a=at(v,'left')
    b=at(v,'right')
    assert np.array_equal(a[v[:,0]>=0],v[v[:,0]>=0])
    assert np.array_equal(b[v[:,0]<=0],v[v[:,0]<=0])
    c=at(v,'narrow')
    assert np.array_equal(c,at(a,'right')) and np.array_equal(c,at(b,'left'))
    assert np.array_equal(v,at(v,'rest'))
    return dict(invalid_inputs_rejected=len(bad),opposite_unchanged=True,
                bilateral_equals_both_orders=True,rest_exact_from_base=True)
