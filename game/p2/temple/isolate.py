"""TM1. Compare baked Blender guides to the pinned P2.50f controls."""
from pathlib import Path
import hashlib,json,sys
import numpy as np

if not __debug__:raise RuntimeError("enable assertions")
dist=Path(__file__).resolve().parents[1]/"dist"
def snapshot(folder,version):
    m=json.loads((dist/f"LIVS-P2.{version}-Win64.json").read_bytes())
    data={}
    for filename,entry in m["baked"].items():
        b=(folder/filename).read_bytes()
        assert len(b)==entry["bytes"] and hashlib.sha256(b).hexdigest()==entry["sha256"],filename
        data[filename]=b
    return data

a,b=(snapshot(Path(d),v) for d,v in zip(sys.argv[1:],["50f","51d"],strict=True))
changed=sorted(k for k in a if a[k]!=b[k])
assert changed==["F2.bin","F3.bin","M2.bin","M3.bin"]
for k in changed:
    before,after=[np.frombuffer(z[k],"<f").reshape(-1,3) for z in (a,b)]
    assert before.shape==after.shape==(720*18,3)
    assert np.isfinite(after).all()
    n=720*17
    assert np.array_equal(before[n:],after[n:])
    delta=np.linalg.norm((after[:n]-before[:n]).reshape(720,17,3),axis=2)
    assert not delta[:184].any() and not delta[:,:3].any()
    print(k,"changed curves",np.count_nonzero(delta.max(axis=1)),"of 720, peak mm",round(float(delta.max()*1000),3))
print("PASS all first three knots, wisp and cap curves, low roots, short styles and non-hair files unchanged")
