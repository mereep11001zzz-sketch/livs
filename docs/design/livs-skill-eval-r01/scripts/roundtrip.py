"""Build, package, read back and challenge each arm, without starting model inference."""
import json
import tempfile
from pathlib import Path as P
from packs import BASE,build,manifest
from make_archive import export
from campaign import PLAN,aggregate,request
from unpack import restore

def run(tmp):
    top=tmp/'snapshots'
    top.mkdir()
    for case in ('catalog','g1','form'):
        expected=json.loads((BASE/'logs/inventory'/f'{case}.json').read_text())
        actual=build(top,case)
        assert actual==expected
    evidence=export(top,tmp/'transport')
    assert evidence==json.loads((BASE/'logs/archive-readback.json').read_text())
    for case,labels in PLAN['arm_map'].items():
        inv=json.loads((BASE/'logs/inventory'/f'{case}.json').read_text())
        for code in labels:
            packet=tmp/'transport'/code
            target=tmp/'fresh'/code
            assert (packet/'request.txt').read_text()==request(case)==(BASE/f'setup/{case}-request.txt').read_text()
            restore(packet/'input.tar',evidence[code]['tar_sha256'],inv[code]['head'],target)
            assert manifest(target)==inv[code]['files']
            print('ok',case,code,len(inv[code]['files']),'files','raw tree',inv[code]['head'],flush=True)
        assert aggregate(case,tmp/'missing')['status']=='not_run'
    try:
        restore(packet/'input.tar','0'*64,inv[code]['head'],tmp/'reject')
    except ValueError as err:
        assert 'digest' in str(err) and not (tmp/'reject').exists()
    else:
        raise AssertionError('accepted damaged transport')
    print('rejected deliberately wrong archive digest before extraction')
    for case,ids in PLAN['arm_map'].items():
        for i,code in enumerate(ids):
            directory=tmp/'invalid'/case/code
            directory.mkdir(parents=True)
            (directory/'record.json').write_text('{}')
            result=aggregate(case,tmp/'invalid')
            assert result['comparison'] is None
            assert result['status']==('incomplete' if i<3 else 'review_required')
    print('no submission, incomplete inventory and invalid receipts prevent scoring')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        run(P(d))
