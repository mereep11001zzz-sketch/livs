"""BF9. Origin gap and longitudinal range in the split-head sample."""
import csv,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from attachment import frames,tree
from extended import frames as original
if not __debug__:raise RuntimeError('assertions required')

def report(old,new,dst):
    with dst.open('w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['rig','profile','frame']+[label+'_'+k for label in ['super','deep'] for k in 'near_mm far_mm min max edge_min edge_max last_pair'.split()])
        for s in 'MF':
            before=(frames if '--origins' in sys.argv else original)(old/(s+'.sample'))
            after=frames(new/(s+'.sample'))
            for a,r in zip(before,after,strict=True):
                k,i,b,t,m,_,_=r
                assert (k,i)==a[:2]
                for j in [2,3,6]:assert np.array_equal(a[j],r[j])
                if '--allocation' in sys.argv:
                    for lo,hi in [(0,240),(240,480),(480,720),(720,912)]:
                        assert np.array_equal(a[4][lo:lo+32],m[lo:lo+32])
                        assert np.array_equal(a[4][hi-48:hi],m[hi-48:hi])
                else:assert np.array_equal(a[4][:480],m[:480])
                hum=tree(b,t[t.max(1)<208])
                row=[s,k,i]
                if not i:ref={}
                for lo,hi in [(480,720),(720,912)]:
                    if '--origins' in sys.argv and '--allocation' not in sys.argv:
                        # Every distal point and its last three sections.
                        assert np.array_equal(a[4][hi-64:hi],m[hi-64:hi])
                    v=m[lo:hi].astype('d').reshape(-1,16,3)
                    gap=np.array([hum.find_nearest(p)[3] for p in v[0].tolist()])*1000
                    adj=np.diff(v,axis=0)
                    center=np.linalg.norm(adj.mean(1),axis=1)
                    edges=np.linalg.norm(adj,axis=2)
                    if not i:ref[lo]=center,edges
                    length=center/ref[lo][0]-1.
                    wall=edges/ref[lo][1]-1.
                    end=center[-2:].sum()/ref[lo][0][-2:].sum()-1.
                    row.extend(round(float(x),7) for x in (gap.min(),gap.max(),length.min(),length.max(),wall.min(),wall.max(),end))
                w.writerow(row)
if __name__=='__main__':report(*map(Path,sys.argv[-3:]))
