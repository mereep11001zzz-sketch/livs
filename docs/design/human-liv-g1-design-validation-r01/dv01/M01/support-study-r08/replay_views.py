"""指定案の保存済みの試写を、選択した画角だけ、または全画角再計算する。"""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE))
import support_views


def main(base,out,code,*keys):
    record=json.loads((HERE/code/'views.json').read_text())
    if str(code) not in ('R07','HA','HB','HC','HD','PA','PB','PC'):
        raise ValueError(code)
    keys=keys or tuple(record['views'])
    assert all(k in record['views'] for k in keys)
    support_views.main(base,out,code,*keys)
    current=json.loads((Path(out)/code/'views.json').read_text())
    assert record.get('edit')==current.get('edit')
    for key in keys:
        a,b=(d['views'][key] for d in (record,current))
        for field in ('matrix_m','projection','width_mm','frame','shift','uniform','reflected_lamps','n'):
            assert a[field]==b[field]
        print('IDAT',key,a['idat']==b['idat'])


if __name__=='__main__':
    main(*sys.argv[sys.argv.index('--')+1:])
