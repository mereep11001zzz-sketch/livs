"""Retrieve *only* the pinned LIVS design inputs and evaluation keys. No branch reads."""
from pathlib import Path as P
import subprocess as sp
import hashlib
import csv
import sys
import io
import json
from PIL import Image

BASE = P(__file__).resolve().parents[1]
REVISIONS = {'r03':'6dab5c7934d1d2581fe0368db01c7e4cbece4362', 'r04':'b3a2a199a0f184506edd17949f49fc21a930f4ed'}
DV = 'docs/design/human-liv-g1-design-validation-r01/dv01/'
SOURCE = 'docs/design/human-liv-baseline-r03/'
KING = BASE/'judge/g1/source'
DATA = BASE/'inputs/g1'
def sha(data):
    return hashlib.sha256(data).hexdigest()

def acquire(database):
    def git(*argv):
        return sp.check_output(['git','-C',database,*argv])
    ledger = []
    def get(rev, rel, output):
        ref = REVISIONS[rev]+':'+rel
        oid = git('rev-parse',ref).decode().strip()
        data = git('show',ref)
        assert data and not data.startswith(b'version https://git-lfs')
        assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==oid
        dims = ''
        if output.suffix == '.png':
            with Image.open(io.BytesIO(data)) as im:
                dims = '%dx%d'%im.size
                im.load()
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_bytes(data)
        ledger.append([REVISIONS[rev],rel,oid,sha(data),len(data),dims,output.relative_to(BASE)])
        return sha(data)
    approved = json.loads(git('show',REVISIONS['r04']+':'+DV+'inputs.json'))['files']
    for who in ['M01','F01']:
        ref = SOURCE+f'approved-{who}-face-crop.png'
        original = get('r04',ref,KING/f'{who}-original.png')
        assert approved[ref.removeprefix('docs/design/')]['sha256']==original
        for rev in REVISIONS:
            src = f'{who}/{rev}/'
            get(rev,DV+src+'cameras.json',KING/f'{who}-{rev}-camera.json')
            get(rev,DV+src+'render-points.json',KING/f'{who}-{rev}-points.json')
            for view in ['art_head','head_front','head_q35','head_right']+(['eyes','nose_q'] if rev=='r03' else []):
                key = get(rev,DV+src+f'renders/1-{view}.png',KING/f'{who}-{rev}-{view}.png')
                if view=='art_head':
                    summary = json.loads(git('show',REVISIONS[rev]+':'+DV+src+'comparison/face-summary.json'))
                    assert key==summary['render_sha256']
            get(rev,DV+src+'comparison/face.csv',KING/f'{who}-{rev}.csv')
    for rev,path in [('r03','review-r03.md'),('r04','visibility-r04/read-by-point.csv'),('r04','visibility-r04/read-classes.csv')]:
        get(rev,DV+'qa/'+path,KING/(P(path).name+".txt" if path.endswith(".md") else P(path).name))
    with (BASE/'judge/g1/sources.csv').open('w') as stream:
        rows=csv.writer(stream,lineterminator='\n')
        rows.writerow(['revision','path','git_blob','sha256','bytes','size','archive'])
        rows.writerows(ledger)
    print('verified',len(ledger),'immutable source files,',sum(x[4] for x in ledger),'bytes')

if __name__=='__main__':
    acquire(sys.argv[1])
