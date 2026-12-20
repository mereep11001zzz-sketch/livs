"""Distal brachialis and three elbow bones throughout the controlled path."""
import csv,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

def frames(src):
    def array(kind='f'):
        return np.frombuffer(stream.read(int.from_bytes(stream.read(4),'little')),'<'+kind).reshape(-1,3)
    with src.open('rb') as stream:
        for k in range(11):
            bone,flex=array('i'),array('i')
            for i in range(134):
                b,q,rot=array(),array(),array()
                assert b.shape==(544,3) and q.shape==(720,3) and rot.shape==(6,3)
                yield k,i,b,bone,q,flex,rot
        assert not stream.read(1)
def tree(p,t):return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
def scan(b,bone,q,flex):
    t=tree(b,bone)
    hits=t.overlap(tree(q,flex))
    c=tree(b,bone[(bone<208).all(1)])
    dist=[c.find_nearest(p)[3]*1000 for p in q[208:].tolist()]
    return [sum(lo<=bone[j,0]<hi for j,_ in hits) for lo,hi in [(0,208),(208,368),(368,544)]]+[round(min(dist),5),min((int(flex[j].min())//16 for _,j in hits),default=-1)]

def distances(src,dest):
    with dest.open('w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow("rig profile frame humerus ulna radius humerus_mm first_ring ulna_mm tip_center_mm biceps internal".split())
        for s in 'MF':
            for k,i,b,t,q,f,r in frames(src/(s+'.sample')):
                u=tree(b,t[(t[:,0]>=208)&(t[:,0]<368)])
                heads=tree(q,f[f.max(1)<480])
                dt=f[f.min(1)>=480]-480
                assert len(dt)==476
                deep=tree(q[480:],dt)
                pairs=len(deep.overlap(heads))
                self_hits=sum(1 for left,right in deep.overlap(deep) if left<right and not set(dt[left]).intersection(dt[right]))
                ring=q[704:]
                near=min(u.find_nearest(x)[3]*1000. for x in ring)
                c=u.find_nearest(ring.mean(0))[3]*1000.
                w.writerow([s,k,i,*scan(b,t,q[480:],dt),round(near,5),round(c,5),pairs,self_hits])
if __name__=='__main__':
    src=Path(sys.argv[-1])
    distances(src,src/'arm.csv')
