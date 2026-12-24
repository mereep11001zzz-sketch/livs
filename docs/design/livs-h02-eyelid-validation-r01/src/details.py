"""Reopen or regenerate the eight static follow-ups and compare them with the archived tables."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import anchor,corner,edge
from eye import ROOT
from edit import token
from audit import writecsv
import json,hashlib

def check(original,output,generate):
    rows=[]
    for phase,count in (('paired',4),('corner',2),('edge',2)):
        dest=output/phase
        files=original/phase
        source=None if generate else files
        if phase=='paired':
            anchor.run(original,dest,35,False,source)
        elif phase=='corner':
            corner.main(original/'focus',dest,False,source)
        else:
            edge.run(original,dest,False,source)
        ledger=ROOT/'data'/phase
        files=dest if generate else files
        expected=sorted(ledger.glob('*-manifest.json'))
        assert len(expected)==len(list(files.glob('*.blend')))==count
        for q in expected:
            obj=q.stem.removesuffix('-manifest')
            ref=token(json.loads(q.read_text()))
            actual=token(json.loads((dest/q.name).read_text()))
            assert ref==actual,(phase,obj)
            rows.append(dict(group=phase,source=obj,contract=ref))
        for q in list(ledger.glob('*.csv'))+list(ledger.glob('sections.json')):
            assert q.read_bytes()==(dest/q.name).read_bytes(),q.name
        print('DETAILS',phase,count,'rebuilt' if generate else 're-read',flush=True)
    writecsv(output/'details.csv',rows)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    source,dest=map(Path,args[:2])
    if 'rebuild' in args:
        assert source.resolve()==dest.resolve()
    check(source,dest,'rebuild' in args)
