"""Operator-only release utility. Write SHA-256 for every staged file apart from this ledger."""
from pathlib import Path as P
from hashlib import sha256
from subprocess import check_output

base=P(__file__).resolve().parents[1]
if __name__=='__main__':
    def git(*args):
        return check_output(['git','-C',base,*args]).decode()
    assert git('branch','--show-current').strip()=='work/livs-skill-eval-r01'
    files=sorted(git('ls-files','-z','--','.').strip('\0').split('\0'))
    rows=[]
    for name in files:
        if name=='SHA256SUMS':
            continue
        p=base/name
        assert p.is_file() and not p.is_symlink()
        h=sha256(p.read_bytes()).hexdigest()
        rows.append(h+'  '+name+'\n')
    (base/'SHA256SUMS').write_text(''.join(rows))
    print(len(rows),'digests')
