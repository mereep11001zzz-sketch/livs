"""Check the supplemental 2D views verbatim, and align the existing audit to its named inputs."""
from pathlib import Path
import hashlib, json, csv
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
DES=HERE.parents[2]
R02=DES/'human-liv-adult-reference-r02'
R03=DES/'human-liv-baseline-r03'
AUD=DES/'human-liv-silhouette-audit-r02'
SOURCE='9d0d920d715d77c243efc0890fc014a18120ec8c'
EXPECTED={
    R02/'original-concept.png':'c9d777bff939f41ff35353ca043510a573b4aaa0',
    R02/'male-head-r02.png':'866b5558af0b88d792a5452ce5041ecc7afe0a6e',
    R02/'female-head-r02.png':'05065ecfd73c474f5c174c534b0a299805a07ca8',
    R02/'male-body-r02.png':'f9c241626ecc90e97a30234eb0927e2dca35f625',
    R02/'female-body-r02.png':'4e3bcf9b916934870d9d613f37a19b5fc7177311',
    R02/'original-hair-off-draft.png':'1b7b6914b5c5baa34051f9bd83c711e2d0bcfdf5',
    R03/'M01-hidden-angle-draft.png':'1c07e5cf5e23a3f220f91484eb93b9915b97d6db',
    R03/'F01-hidden-angle-draft.png':'1e68e194213c9a993c3356508433de1b864a6322',
    R03/'turnaround-aligned-r03.png':'8c4a8850a0006d1eb030f44663d38ec7cceef250',
    R02/'README.md':'86d5ee74598884e15a622f9760e08f2aa1bbf38a',
    R03/'README.md':'f36a8349d276037246a6da204fb489784cf71fd6',
    AUD/'README.md':'a544de477ca190e144eb53286fdc83574d4d6ac2',
    AUD/'audit.py':'0d0d55ae140055c7a956fdd69c2003da4a4d7637',
    AUD/'segmentation.json':'ab22c8c10133e52839c1f6e7dd46e7c241535910',
    AUD/'aligned-masks.npz':'16db43d3eced87928043f747b621454f079f553e',
    AUD/'summary.csv':'2d7546df9dadcb48f294634f83ecb09fb50e73a7',
    AUD/'bands.csv':'620e973438ef20eebe5afcdca2bffbcdf3341b96'}
def intake():
    report=[]
    for p,ref in EXPECTED.items():
        data=p.read_bytes()
        sha=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\x00'+data).hexdigest()
        assert sha==ref,p
        f=dict(path=p.relative_to(DES).as_posix(),bytes=len(data),git_blob=sha,sha256=hashlib.sha256(data).hexdigest())
        if p.suffix=='.png':
            im=Image.open(p)
            im.load()
            f.update(size=im.size,mode=im.mode)
        report.append(f)
    out=[]
    with np.load(AUD/'aligned-masks.npz') as data,(AUD/'summary.csv').open() as fp:
        for row in csv.DictReader(fp):
            if int(row['threshold'])!=32:continue
            k=row['person']+'_'+row['pair']
            x,y=[data[k+'_'+ch][10:-20] for ch in 'AB']
            value=float((x&y).sum()/(x|y).sum())
            assert abs(value-float(row['iou']))<.0000051
            out.append(dict(pair=k,step_mm=2,original_best_translation_mm=float(row['shift_mm']),rechecked_iou=value))
    assert len(out)==4
    return dict(snapshot=SOURCE,files=report,prior_audit=out)
if __name__=='__main__':
    d=intake()
    (HERE/'inputs.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(len(d['files']),'verified files,',len(d['prior_audit']),'opposing pairs')
