"""Retain P2.51d as control. Compare the isolated candidate with its motion traces."""
import sys,hashlib,json
from pathlib import Path
import numpy as np

if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]
def load(d,v):
    manifest=json.loads((root/f'dist/LIVS-P2.{v}-Win64.json').read_bytes())
    data={}
    for n,r in manifest['baked'].items():
        b=(d/n).read_bytes()
        assert r['sha256']==hashlib.sha256(b).hexdigest()
        data[n]=b
    return data
a=load(Path(sys.argv[1]),'51d')
b=load(Path(sys.argv[2]),'52d')
assert sorted(n for n in a if a[n]!=b[n])==['F2.bin','M2.bin']
for n in ('M2.bin','F2.bin'):
    x,y=[np.frombuffer(s[n],'<f').reshape(-1,3) for s in (a,b)]
    assert x.shape==y.shape==(720*18,3) and np.isfinite(y).all()
    assert np.array_equal(x[720*17:],y[720*17:])
    diff=(x-y)[:720*17].reshape(720,17,3)
    assert not diff[:,:9].any() and not diff[:184].any()
    touched=np.any(diff,axis=(1,2)).sum()
    assert touched==104
    print(n,touched,'curves, knots 9..16 only, peak mm',np.linalg.norm(diff,axis=2).max()*1000)
