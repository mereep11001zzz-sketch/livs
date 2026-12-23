"""Retrieve the six *supplementary* reference boards from the specified local Git object.
No checkout, no branch switching, no network call, and no dependence on a mutable URL.
"""
import json, hashlib, subprocess, io, os
from pathlib import Path
from functools import lru_cache
from PIL import Image
from intake import HERE
PREVIOUS='939321e2b2ab2427a73a2885a883818800fc7598'
REV='eac30abf27dc9aaaa283bd2ecc0d2d90f2d0e426'
REL='docs/design/human-liv-reference-refresh-r01'
COLUMNS={'M01':[0,460,887,1308,1774],'F01':[0,408,768,1121,1536]}
META=['README.md','head-close-manifest.json','image-manifest.json','coverage.csv','compare.py','silhouette-check.json']
@lru_cache(None)
def read(name):
    root=os.environ.get('DV_REFRESH')
    if root:
        f=Path(root)/name
        data=f.read_bytes()
        ref=json.loads((HERE/'supplement.json').read_text())
        if hashlib.sha256(data).hexdigest()!=ref['files'][name]['sha256']:raise ValueError(f)
        return data
    return subprocess.check_output(['git','show',REV+':'+REL+'/'+name],cwd=HERE)
def board(name):
    src=read(name)
    rec=next(r for r in json.loads(read('head-close-manifest.json' if '-head-close-' in name else 'image-manifest.json')) if r['filename']==name)
    assert len(src)==rec['bytes'] and hashlib.sha256(src).hexdigest()==rec['jpeg_sha256']
    im=Image.open(io.BytesIO(src)).convert('RGB')
    assert im.size==(rec['width'],rec['height'])
    return im
def verify():
    manifest=json.loads(read('image-manifest.json'))
    manifest+=json.loads(read('head-close-manifest.json'))
    report={'commit':REV,'supersedes':PREVIOUS,'folder':REL,'files':{},'additional_views':0}
    for name in META+[r['filename'] for r in manifest]:
        data=read(name)
        d=dict(bytes=len(data),git_blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest(),
               sha256=hashlib.sha256(data).hexdigest())
        if name.endswith('.jpg'):
            n=6 if 'head' in name else 4 if 'underwear' in name else 8
            old='head-oblique' in name
            d.update(dimensions=board(name).size,views=n,history_only=old)
            if not old:report['additional_views']+=n
        report['files'][name]=d
    cases=json.loads(read('silhouette-check.json'))
    assert len(cases)==12 and report['additional_views']==36
    report.update(previous_comparisons=len(cases),prior_iou=[d for d in cases if d['threshold']==32])
    return report
if __name__=='__main__':
    report=verify()
    (HERE/'supplement.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(len(report['files']),'files,',report['additional_views'],'views,',report['previous_comparisons'],'cases')
