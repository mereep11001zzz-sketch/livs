"""BF11 second control. Shift the shared depth boundary in pose space.
Diagnostic only. This is not a game deformation or a runtime acceptance test.
"""
import csv,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from attachment import frames,component,cross,tree
from widen import volume
def ramp(x,a,b):
    y=np.clip((x-a)/(b-a),0,1)
    return y*y*(3-2*y)
def step(b,t,q,f,r,gain):
    groups=[]
    vals=[]
    bone=tree(b,t)
    c=b[:208].reshape(13,16,3).mean(1)
    u=c[8]-c[6]
    axis=u/np.linalg.norm(u)
    front=r[2]-r[2].dot(axis)*axis
    front/=np.linalg.norm(front)
    for j,(lo,hi) in enumerate([(0,240),(240,480),(480,720),(720,912)]):
        v=q[lo:hi].copy().reshape(-1,16,3)
        tri=component(f,lo,hi)
        z=np.arange(len(v))
        p=(v.mean(1)-c[6])@u/(u@u)
        band=ramp(p,-.35,.17)*ramp(p,1.25,.74)
        dz=np.sin(np.arange(16)*np.pi/8)
        if j<2:
            band*=ramp(z,1,4)*ramp(z,12,10)
            depth=.77-.41*dz
        else:
            band*=ramp(z,1,3)*ramp(z,len(v)-3,len(v)-5)
            depth=.49+.31*dz if j==2 else .06+.10*dz
        v+=(band[:,None,None]*depth[None,:,None])*front*gain
        x=v.reshape(-1,3)
        assert np.array_equal(x[:32],q[lo:lo+32]) and np.array_equal(x[-48:],q[hi-48:hi])
        m=tree(x,tri)
        groups.append(m)
        active=tri[band[tri//16].max(1)>1.e-7]
        hit=len(tree(x,active).overlap(bone)) if len(active) else 0
        own=sum(i<k and not set(tri[i]).intersection(tri[k]) for i,k in m.overlap(m))
        vals.append((volume(x,tri),hit,own))
    hits=[len(groups[a].overlap(groups[d])) for a,d in [(0,1),(2,3),(0,2),(0,3),(1,2),(1,3)]]
    vol,bones,own=np.sum(vals[:2],0)
    second,b2,o2=np.sum(vals[2:],0)
    return [round(vol,6),round(second,6),int(bones+b2),int(own+o2),hits[0],hits[1],sum(hits[2:])]
def run(src,out):
    with out.open('w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow('rig profile frame mm bic_ml bra_ml bone self bic_pair bra_pair between'.split())
        for s in 'MF':
            for k,i,b,t,q,f,r in frames(src/(s+'.sample')):
                if i not in [0,15,25,40,56,71,95]:continue
                for mm in ([0,1,2,4,6,8] if s=='M' else [0,.5,1,2,3,4]):
                    w.writerow([s,k,i,mm,*step(b,t,q,f,r,mm*.001)])
if __name__=='__main__':run(*map(Path,sys.argv[-2:]))
