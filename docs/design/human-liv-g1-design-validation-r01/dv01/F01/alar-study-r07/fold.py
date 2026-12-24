"""Only the outer alar roll and crease of DV01-06, in millimetres."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np

SOURCE='83c72c654f61763f8d2af10742f1bf9755082bfa041f73c5362e54c47fd001ad'
CAMERA='564b509a2aecfeaed857afe42ac81cfe6f274b1127b12e709193a03b2c628198'


def gate(x,a,b):
    q=np.clip((x-a)/(b-a),0.,1.)
    return q*q*(3.-2.*q)


def g(x):return np.exp(-x*x)


def edit(p,variant):
    x,y,z=p.T
    i=np.flatnonzero((np.abs(x)>13.4)&(np.abs(x)<31.)&(y>119.)&(z>1527.)&(z<1553.))
    x,y,z=p[i].T
    a=np.abs(x)
    low=gate(z,1537.5,1534.2)
    # Lower medial support of the alar wing stays with the nostril.
    mask=gate(a,13.5+2.06*low,20.65)*gate(a,30.,23.)
    mask*=gate(z,1527.,1533.9)*gate(z,1552.,1542.)*gate(y,119.,129.)
    at=a+.07*(z-1537.)
    size=.99+.18*(x>0)
    if variant=='A':
        inward=1.68*size*mask*g((z-1537.8)/7.84)
        roll=.62*g((at-16.79)/2.23)-1.28*g((at-20.15)/2.08)+.14*g((at-25.21)/3.)
        shape=gate(a,13.5+2.06*low,16.99+1.93*low)*gate(a,30.,24.)
        dy=roll*shape*g((z-1537.54)/6.16)*gate(z,1527.,1533.9)*gate(z,1552.,1541.)*gate(y,119.,129.)
    elif variant=='B':
        inward=2.26*size*mask*g((z-1537.92)/6.91)
        roll=.94*g((at-16.79)/2.68)-1.73*g((at-20.02)/1.86)+.24*g((at-25.21)/3.)
        shape=gate(a,13.5+2.06*low,16.99+1.93*low)*gate(a,30.,24.)
        dy=roll*shape*g((z-1537.54)/6.06)*gate(z,1527.,1533.9)*gate(z,1552.,1541.)*gate(y,119.,129.)
    elif variant=='C':
        # A crescent around the ala instead of a vertical furrow. Keep the
        # root high at mid-height and round it toward the nostril below.
        span=gate(z,1527.9,1533.1)*gate(z,1549.6,1541.3)*gate(y,119.,129.)
        lower=gate(z,1537.7,1531.)
        h=z-1538.2
        fall=.059*h*h+.60*lower
        root=20.73-np.minimum(fall,5.7)
        outside=gate(a,13.5+2.06*low,20.74-.96*lower)*gate(a,29.74,22.32)
        inward=(1.09+1.32*lower+.49*gate(z,1539.1,1544.5))*size*outside*span*g(h/8.9)
        select=gate(a,13.5+2.06*low,17.06+.62*low)*gate(a,29.45,23.14)*span
        roll=.57*g((a-(16.97-.41*lower))/2.26)*g(h/4.78)
        groove=.99*g((a-root)/2.23)*g(h/6.46)
        rim=.49*g((a-17.39)/3.04)*g((z-(1531.23+.66*(a-15.)))/1.77)
        dy=(roll-groove-rim)*select
    elif variant=='D':
        # Shorten the transition near the middle of the lateral wall.
        # At the lower end a crescent separates the root and aperture.
        h=z-1537.76
        span=gate(z,1528.,1533.4)*gate(z,1550.,1542.)*gate(y,119.,129.)
        lower=gate(z,1537.4,1532.3)
        outer=gate(a,13.5+2.06*low,20.93-.43*lower)*gate(a,29.84,21.94)
        inward=(1.95+.63*lower+.46*gate(z,1538.1,1543.6))*size*outer*span*g(h/8.84)
        root=20.28-.034*h*h-.52*lower
        radius=2.19+.32*lower
        select=gate(a,13.5+2.06*low,17.12+.88*low)*gate(a,29.46,22.68)*span
        roll=.70*g((a-16.8)/2.53)*g(h/4.34)
        groove=(1.02-.42*lower)*g((a-root)/radius)*g(h/6.23)
        dy=(roll-groove)*select
    else:raise ValueError(variant)
    d=np.column_stack((-inward*np.sign(x),dy,np.zeros(len(a))))
    k=np.linalg.norm(d,axis=1)>1e-5
    return i[k],d[k]


def make(folder,p,t,variant):
    ids,d=edit(p,variant)
    fixed=np.ones(len(p),bool);fixed[ids]=False
    faces=np.flatnonzero(~fixed[t].all(axis=1));ring=np.unique(t[faces]);ring=ring[fixed[ring]]
    q=p.copy();q[ids]+=d
    def geom(a):
        A,B,C=a[t[faces]].transpose(1,0,2)
        cross=np.cross(B-A,C-A);m=np.linalg.norm(cross,axis=1)
        return cross/m[:,None],m*.5
    n0,a0=geom(p);n1,a1=geom(q)
    dot=np.sum(n0*n1,axis=1)
    folder.mkdir(exist_ok=False)
    result=dict(variant=variant,source_sha256=SOURCE,camera_sha256=CAMERA,ids=len(ids),faces=len(faces),
                boundary=len(ring),units='mm',min_xyz=p[ids].min(axis=0).tolist(),max_xyz=p[ids].max(axis=0).tolist(),
                min_d=d.min(axis=0).tolist(),max_d=d.max(axis=0).tolist(),min_normal_dot=float(dot.min()),
                area_ratio=[float((a1/a0).min()),float((a1/a0).max())],max_diameter=float(np.linalg.norm(d,axis=1).max()))
    print(result)
    (folder/'geometry.json').write_text(json.dumps(result,indent=2)+'\n')
    if dot.min()<=0:raise ValueError('reversal')
    np.savez_compressed(folder/'delta.npz',ids=ids,base=p[ids],delta=d,face_ids=faces,ring_fixed=ring)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('native',type=Path)
    ap.add_argument('variant',nargs='+')
    cfg=ap.parse_args()
    data=np.load(cfg.native,allow_pickle=False)
    p,t=data['Body'],data['Body_T']
    assert hashlib.sha256(np.ascontiguousarray(p)).hexdigest()=='89e2d7e996e38fc1618f921963aaf803c31af1c520c40ec6d60cd561b40cd607'
    assert hashlib.sha256(np.ascontiguousarray(t)).hexdigest()=='71898fbb80e10aa2af90d7413cda94890f790640d2fde1286f12565182b3f23f'
    for variant in cfg.variant:make(Path(variant),p,t,variant)
