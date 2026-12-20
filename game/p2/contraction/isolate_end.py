"""Verify full and reduced geometry before/after insertion of the activation field."""
import sys,json,hashlib,io
from pathlib import Path
import numpy as np
if not __debug__:raise RuntimeError('assertions required')
root=Path(__file__).resolve().parents[1]

def source(path,v):
    meta=json.loads((root/f'dist/LIVS-P2.{v}-Win64.json').read_bytes())
    data={}
    for name,entry in meta['baked'].items():
        b=(path/name).read_bytes()
        assert hashlib.sha256(b).hexdigest()==entry['sha256']
        data[name]=b
    return data

def layers(data):
    f=io.BytesIO(data)
    def get():return f.read(int.from_bytes(f.read(4),'little'))
    header=json.loads(get())
    out=[]
    for i in range(5):
        mesh=[get() for k in range(5)]
        fields={name:(get(),get()) for name in json.loads(get())}
        out.append((mesh,fields))
    assert not f.read(1)
    return header,out

a=source(Path(sys.argv[1]),'53d')
b=source(Path(sys.argv[2]),'53h')
assert sorted(n for n in b if b[n]!=a[n])==['F.bin','M.bin']
for name in ('M.bin','F.bin'):
    h0,before=layers(a[name])
    h1,after=layers(b[name])
    for h in (h0,h1):
        for lod in range(2):
            arm=h['depots'][lod]['DepotArm']
            for i,degree in enumerate((2,1)):
                arm[i]=[row for row in arm[i] if 'BellyGrip' not in row[:degree]]
    assert h0==h1
    for i,((ma,fa),(mb,fb)) in enumerate(zip(before,after)):
        assert set(fa)==set(fb)
        if i!=3:assert ma==mb
        else:
            assert ma[2:]==mb[2:]
            start,end=next(p[-2:] for p in h1['arm_paths']['Muscle'] if p[:2]==['Brachialis','L'])
            for j in (0,1):
                v,w=[np.frombuffer(m[j],'<f').reshape(-1,3) for m in [ma,mb]]
                ids=np.where((v!=w).any(axis=1))[0]
                assert ids.min()>=end-(32 if j==0 else 48) and ids.max()<end
                if j==0:assert len(ids)==32
            print(name,'changed 32 distal vertices, no change to bone weights')
        for k in fa:
            if fa[k]==fb[k]:continue
            if i in (0,1,4) and k in ('BellyGrip','BellyGripNormal'):continue
            assert i==3 and k=='UpperArm' and fa[k][0]==fb[k][0]
            x,y=[np.frombuffer(f[k][1],'<f') for f in [fa,fb]]
            assert abs(x-y).max()<2.e-9
            print('UpperArm rounding, m',abs(x-y).max())
print('PASS all twelve baked inputs. Rest skin, joints, weights, unrelated fields and other assets preserved.')
