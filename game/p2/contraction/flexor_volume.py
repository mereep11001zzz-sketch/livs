"""BF11. Compare the two flexors within each individual, at rest.
Closed geometry includes simplified tendon ends. No population scaling.
"""
from pathlib import Path
import sys,csv
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from attachment import frames,component,closed,cross
def volumes(frame):
    k,i,b,t,m,f,_=frame
    assert not i
    out=[]
    for lo,hi in [(0,240),(240,480),(480,720),(720,912)]:
        tri=component(f,lo,hi)
        closed(tri)
        v=m[lo:hi].astype('d')
        x=v[tri]-v.mean(0)
        ml=-np.sum(cross(x)*x[:,0])*1e6/6.
        assert ml>0
        out.append(ml)
    return [*out,sum(out[2:])/sum(out[:2])]
def report(old,new,dst):
    with dst.open('w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['rig','profile']+[tag+'_'+key for tag in ['old','new'] for key in ['long_ml','short_ml','super_ml','deep_ml','bra_to_bic']])
        for s in 'MF':
            for l,r in zip(frames(old/(s+'.sample')),frames(new/(s+'.sample')),strict=True):
                if l[1]:continue
                assert l[:2]==r[:2]
                a,b=volumes(l),volumes(r)
                if '--allocation' in sys.argv:
                    assert b[4]>a[4] and abs(sum(b[:4])/sum(a[:4])-1)<.03
                else:assert a[:2]==b[:2]
                w.writerow([s,l[0],*[round(x,7) for x in a+b]])
if __name__=='__main__':report(*map(Path,sys.argv[-3:]))
