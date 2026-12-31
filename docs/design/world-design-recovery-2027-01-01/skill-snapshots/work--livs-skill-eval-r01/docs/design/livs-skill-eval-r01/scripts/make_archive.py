"""Worker transport. Export only verified contents, without training history, refs or assessor files."""
from pathlib import Path as P
import sys,tarfile,subprocess as sp,hashlib,json
from packs import BASE,manifest,git
from campaign import PLAN,request

def export(parent,out):
    out.mkdir(parents=True,exist_ok=False)
    ret={}
    for case,codes in PLAN['arm_map'].items():
        index=json.loads((BASE/'logs/inventory'/f'{case}.json').read_text())
        for name in codes:
            checkout=parent/name
            head=git(checkout,'rev-parse','HEAD')
            assert head==index[name]['head'] and manifest(checkout)==index[name]['files']
            target=out/name
            target.mkdir()
            archive=target/'input.tar'
            sp.run(['git','-C',checkout,'archive','--format=tar','-o',archive.resolve(),head],check=True)
            with tarfile.open(archive) as data:
                hashes={m.name:hashlib.sha256(data.extractfile(m).read()).hexdigest() for m in data if m.isfile()}
                assert hashes==index[name]['files']
                assert all(m.isfile() or m.isdir() for m in data)
            task=request(case)
            (target/'request.txt').write_text(task)
            ret[name]={'tar_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
                       'request_sha256':hashlib.sha256(task.encode()).hexdigest(),'files':len(hashes)}
        assert len({ret[code]['request_sha256']for code in codes})==1
        assert ret[codes[0]]==ret[codes[3]] and ret[codes[1]]==ret[codes[2]]
    return ret

if __name__=='__main__':
    print(json.dumps(export(P(sys.argv[1]),P(sys.argv[2])),indent=2))
