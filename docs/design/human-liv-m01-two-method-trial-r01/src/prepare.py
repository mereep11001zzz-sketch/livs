"""Turn the specified authored controls into a per-process bridge, never a stored base mesh."""
import argparse
from hashlib import sha256
from time import perf_counter
from pathlib import Path
import sys, json
import numpy as np


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def generate(method,stage,dst):
    start=perf_counter()
    if method=='A':
        import loft as design
        import spline
    elif method=='B':
        import cage as design
    else:
        raise ValueError(method)
    corrected=stage=='revised'
    v,q,parts,rings=design.make(corrected)
    assert np.isfinite(v).all() and len(v)<=8000 and q.shape[1]==4
    data=dict(controls=v,faces=q)
    if corrected:
        before,q0,p0,r0=design.make(False)
        assert np.array_equal(q0,q) and parts==p0 and r0==rings
        data['before']=before
    if method=='A':
        m,index,factor,fs=spline.weights(q,len(v),5)
        data.update(indices=index,factors=factor,surface=m@v,spans=fs)
    meta=dict(method=method,stage=stage,parts=parts,rings=rings,
              authoring_sha256=digest(design.__file__),net_sha256=digest(design.Net.__init__.__code__.co_filename),
              control_sha256=sha256(v.astype('<f8').tobytes()+q.astype('<i4').tobytes()).hexdigest())
    data['meta']=np.array(json.dumps(meta))
    with dst.open('xb') as f:
        np.savez(f,**data)
    print('make',method,stage,len(v),len(q),meta['control_sha256'],round(perf_counter()-start,3))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('method',choices='AB')
    ap.add_argument('stage',choices=['base','revised'])
    ap.add_argument('out',type=Path)
    a=ap.parse_args()
    generate(a.method,a.stage,a.out)
