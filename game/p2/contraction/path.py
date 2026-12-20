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
                assert b.shape==(544,3) and q.shape==(240,3) and rot.shape==(6,3)
                yield k,i,b,bone,q,flex,rot
        assert not stream.read(1)
def tree(p,t):return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
def scan(b,bone,q,flex):
    t=tree(b,bone)
    hits=t.overlap(tree(q,flex))
    c=tree(b,bone[(bone<208).all(1)])
    dist=[c.find_nearest(p)[3]*1000 for p in q[208:].tolist()]
    return [sum(lo<=bone[j,0]<hi for j,_ in hits) for lo,hi in [(0,208),(208,368),(368,544)]]+[round(min(dist),5),min((int(flex[j].min())//16 for _,j in hits),default=-1)]
if __name__=='__main__':
    src=Path(sys.argv[-1])
    with (src/'scan.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow('rig profile frame humerus ulna radius nearest_mm lowest_ring'.split())
        for s in 'MF':
            for k,i,b,bt,q,qt,rot in frames(src/(s+'.sample')):
                w.writerow([s,k,i,*scan(b,bt,q,qt)])
