"""BF11. Screen isolated radial widening against proximal and distal constraints.
Use the exported, skinned triangles from the baseline. These are diagnostics,
not replacements for an authored volume allocation or a live run.
"""
import sys,csv
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from attachment import frames,tree,component,cross

def volume(x,t):
    p=x[t].astype('d')
    return -np.sum(cross(p)*(p[:,0]-p[:,0].mean(0)))*1e6/6.

def trial(b,t,q,f,gain):
    bone=tree(b,t)
    bic=tree(q,f[f.max(1)<480])
    result=[]
    meshes=[]
    for lo,hi in [(480,720),(720,912)]:
        v=q[lo:hi].astype('d').reshape(-1,16,3)
        tri=component(f,lo,hi)
        z=np.arange(len(v))
        # Keep both anchors, their first collars and the entire elbow.
        taper=np.minimum(np.clip((z-1)/2,0,1),np.clip((len(v)-4-z)/2,0,1))
        x=v+gain*taper[:,None,None]*(v-v.mean(1,keepdims=True))
        assert np.array_equal(v[:2],x[:2]) and np.array_equal(v[-4:],x[-4:])
        x=x.reshape(-1,3)
        m=tree(x,tri)
        meshes.append(m)
        # Test only faces affected by scaling against the three bones.
        active=tri[taper[tri//16].max(1)>0]
        result.extend([round(volume(x,tri),6),len(tree(x,active).overlap(bone)),len(m.overlap(bic)),
            sum(i<j and not set(tri[i]).intersection(tri[j]) for i,j in m.overlap(m))])
    return result+[len(meshes[0].overlap(meshes[1]))]

def run(src,out):
    with out.open('w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow('rig profile frame gain super_ml super_bone super_bic super_self deep_ml deep_bone deep_bic deep_self pair'.split())
        for s in 'MF':
            for k,i,b,t,q,f,r in frames(src/(s+'.sample')):
                if i not in [0,15,25,40,56,71,95]:continue
                for gain in [0,.05,.1,.2,.35,.5]:
                    w.writerow([s,k,i,gain,*trial(b,t,q,f,gain)])
if __name__=='__main__':run(*map(Path,sys.argv[-2:]))
