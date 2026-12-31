"""Standalone operator tool. Recreate exactly one signed-off content tree in a fresh destination."""
import hashlib
import sys
from pathlib import Path as P
import os
import subprocess as sp
import tarfile

def restore(source,expected_archive,expected_head,empty):
    if hashlib.sha256(source.read_bytes()).hexdigest()!=expected_archive:
        raise ValueError('transport digest mismatch')
    empty=empty.resolve()
    empty.mkdir(mode=0o700,parents=True,exist_ok=False)
    env={'PATH':os.environ['PATH'],'HOME':str(empty),'GIT_CONFIG_NOSYSTEM':'1',
         'GIT_AUTHOR_DATE':'2000-01-01T00:00:00Z','GIT_COMMITTER_DATE':'2000-01-01T00:00:00Z'}
    def git(*command):
        return sp.check_output(['git','-c','core.hooksPath=/dev/null','-c','commit.gpgSign=false',
          '-c','user.name=LIVS packet','-c','user.email=worker@invalid.example','-C',empty,*command],
          env=env,text=True).strip()
    with tarfile.open(source,mode='r:') as t:
        for member in t:
            path=P(member.name)
            if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0] not in ('.agents','AGENTS.md','input'):
                raise ValueError('unexpected member')
            item=empty/path
            if member.isfile():
                item.parent.mkdir(parents=True,exist_ok=True)
                with item.open('xb') as stream:
                    stream.write(t.extractfile(member).read())
            elif not member.isdir():
                raise ValueError('unexpected link or device')
    git('init','-q','--template=','-b','task')
    git('add','-f','--','.')
    git('commit','-q','-m','Deterministic task snapshot')
    if git('rev-parse','HEAD')!=expected_head or git('remote') or git('rev-list','--count','--all')!='1':
        raise ValueError('wrong snapshot or available history')
    (empty/'out').mkdir()
    return expected_head

if __name__=='__main__':
    print(restore(P(sys.argv[1]),sys.argv[2],sys.argv[3],P(sys.argv[4])))
