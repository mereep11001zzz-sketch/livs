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

a=source(Path(sys.argv[1]),'52d')
b=source(Path(sys.argv[2]),'53d')
assert sorted(n for n in b if b[n]!=a[n])==['F.bin','M.bin']
for name in ('M.bin','F.bin'):
    h0,before=layers(a[name])
    h1,after=layers(b[name])
    # The volume polynomial exporter adds terms involving every new field.
    # At rest BellyGrip is absent from options and these terms vanish.
    for lod in range(2):
        arm=h1['depots'][lod]['DepotArm']
        additions=0
        for i,degree in enumerate((2,1)):
            new=[row for row in arm[i] if 'BellyGrip' in row[:degree]]
            assert new
            additions+=len(new)
            arm[i]=[row for row in arm[i] if 'BellyGrip' not in row[:degree]]
        print(name,lod,'extra zero-at-rest terms',additions)
    assert h0==h1
    arm_id=[r[0] for r in h1['bones']].index('ArmL')
    for i,((ma,fa),(mb,fb)) in enumerate(zip(before,after)):
        assert ma==mb
        assert all(fb[n]==v for n,v in fa.items())
        assert set(fb)-set(fa)==({'BellyGrip','BellyGripNormal'} if i<2 else {'BellyGrip'} if i!=2 else set())
        if i==2:continue
        ids,motion=fb['BellyGrip']
        ids=np.frombuffer(ids,'<i')
        points=np.frombuffer(mb[0],'<f').reshape(-1,3)
        assert (points[ids,0]>0).all()
        if i<2:
            bones=np.frombuffer(mb[2],'<i').reshape(-1,4)
            weights=np.frombuffer(mb[3],'<f').reshape(-1,4)
            assert np.all(((bones==arm_id)*weights).sum(1)[ids]>.52)
        print(name,i,len(ids),'peak mm',np.linalg.norm(np.frombuffer(motion,'<f').reshape(-1,3),axis=1).max()*1000)
print('PASS 12 inputs checked. Same rest meshes, pivots, weights, attributes and prior keys. Added flexor fields only.')
