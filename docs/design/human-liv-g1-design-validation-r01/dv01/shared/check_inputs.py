"""Re-read fixed design sources. No old mesh, calibrated phantom or outline enters a build."""
from pathlib import Path
import csv, hashlib, json, re, subprocess
from PIL import Image
import numpy as np

OUT=Path(__file__).resolve().parents[1]
D=OUT.parents[1]
ROOT=D.parents[1]
BASE="a75259de77c13d53f226f7858a8a1692f8fa199f"
paths="""human-liv-g1-design-validation-r01/README.md
production-standard.md
01-experience.md
01-human-liv.md
01-human-liv-life-foundations.md
human-liv-life-integration-r01/README.md
01-human-liv-measurement-spec.md
01-human-liv-style-guide.md
human-liv-adult-reference-r02/original-concept.png
human-liv-baseline-r03/approved-M01-face-crop.png
human-liv-baseline-r03/approved-F01-face-crop.png
human-liv-face-identity-r04/README.md
human-liv-face-identity-r04/landmarks.csv
human-liv-face-identity-r04/metrics.csv
human-liv-face-identity-r04/local-contract.csv
human-liv-face-identity-r04/soft-tissue-method.csv
human-liv-integration-r01/completion-matrix.csv
human-liv-production-master-r01/README.md
human-liv-production-master-r01/gate-matrix.csv
human-liv-projection-contract-r01/README.md
human-liv-projection-contract-r01/visual-crosswalk.csv
human-liv-joint-projection-r01/README.md
human-liv-joint-projection-r01/geometry-input-gates.csv
human-liv-joint-projection-r01/point-pair-constraints.csv
human-liv-envelope-constraints-r01/README.md
human-liv-envelope-constraints-r01/section-input-gates.csv""".splitlines()

def check():
    records={}
    for name in paths:
        obj=subprocess.check_output(['git','rev-parse',BASE+':docs/design/'+name],cwd=ROOT,text=True).strip()
        data=(D/name).read_bytes()
        assert hashlib.sha1(b'blob %d\0'%len(data)+data).hexdigest()==obj, name
        records[name]=dict(blob=obj,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
    def rows(name):
        with (D/name).open(encoding='utf-8-sig') as f:
            return list(csv.DictReader(f))
    def sequence(name,key,stem,n):
        assert [r[key] for r in rows(name)]==[f"{stem}{i:02d}" for i in range(1,n+1)]
    sequence("human-liv-integration-r01/completion-matrix.csv","ID","SA",18)
    sequence("human-liv-production-master-r01/gate-matrix.csv","SA","SA",18)
    sequence("human-liv-envelope-constraints-r01/section-input-gates.csv","ID","GI",10)
    nvis=len(rows('human-liv-projection-contract-r01/visual-crosswalk.csv'))
    assert nvis==18
    life=(D/"human-liv-life-integration-r01/README.md").read_text(encoding='utf8')
    ids=[int(k) for k in re.findall(r'^\|\s*HL-F(\d+)\s*\|',life,flags=re.M)]
    assert sorted(ids)==list(range(1,116))
    original='human-liv-adult-reference-r02/original-concept.png'
    assert records[original]['blob']=='c9d777bff939f41ff35353ca043510a573b4aaa0'
    rgb=np.asarray(Image.open(D/original).convert('RGB'))
    assert rgb.shape==(1536,1024,3)
    landmarks=rows('human-liv-face-identity-r04/landmarks.csv')
    people={}
    for p, key in (('M01','c4846832b4b6b2951e94a16096f3338a389908ea'),('F01','f8ffb3639fa122a7a225a624b7828dd6d9e6dba9')):
        name='human-liv-baseline-r03/approved-'+p+'-face-crop.png'
        crop=np.asarray(Image.open(D/name).convert('RGB'))
        assert records[name]['blob']==key
        h,w=crop.shape[:2]
        offsets=[]
        for y,x in np.argwhere((rgb==crop[h//2,w//2]).all(axis=2)):
            x,y=int(x-w//2),int(y-h//2)
            if x>=0 and y>=0 and np.array_equal(rgb[y:y+h,x:x+w],crop):
                offsets.append([x,y])
        assert len(offsets)==1, (p,offsets)
        pts=[r for r in landmarks if r['person']==p]
        assert len(pts)==len({r['feature'] for r in pts})==41
        count=0
        for r in pts:
            if r['visibility'] in ('occluded','unobserved'):
                assert not any(r[k] for k in ['x_px','y_px','uncertainty_px'])
            else:
                assert 0<=int(r['x_px'])<w and 0<=int(r['y_px'])<h
                assert 3<=int(r['uncertainty_px'])<=6
                count+=1
        people[p]=dict(crop_xy=offsets[0],wh=[w,h],visible_or_estimated=count,missing=len(pts)-count)
    assert sum(r['missing'] for r in people.values())==12
    return dict(base=BASE,files=records,checks=dict(people=people,HL_F=len(ids),SA=18,GI=10,V=nvis),
                excluded_as_geometry=['earlier candidates','envelope constraints','provisional joint projections'])
if __name__=='__main__':
    v=check()
    (OUT/'inputs.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(len(v['files']),'inputs',v['checks'])
