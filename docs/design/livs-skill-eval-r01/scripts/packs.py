"""Build disconnected, history-free snapshots. Never point a worker at the source repository."""
import argparse
import hashlib
import json
import os
from pathlib import Path as P
import shutil
import subprocess as sp

BASE=P(__file__).resolve().parents[1]
REPO=BASE.parents[2]
SKILLS=json.loads((BASE/'setup/skills.json').read_text())
INPUTS=json.loads((BASE/'setup/inputs.json').read_text())
MAIN='livs-modeling-art-direction'
TARGET={'g1':'livs-visual-quality-review','form':'livs-reference-reconstruction'}
COMMON={'g1':[MAIN],'form':[MAIN,'livs-organic-sculpt']}
CODES={'g1':['c87e','e49b','a602','f01c'],'form':['e253','c19a','d6fd','b71d']}
ARMS='ABBA'
def sha(data):
    return hashlib.sha256(data).hexdigest()

def manifest(root):
    result={}
    for p in sorted(root.rglob('*')):
        k=p.relative_to(root)
        assert not p.is_symlink(),k
        if '.git' in k.parts or p.is_dir():
            continue
        assert p.is_file() and p.stat().st_nlink==1,k
        result[str(k)]=sha(p.read_bytes())
    return result

def git(path,*cmd):
    return sp.check_output(['git','-c','core.hooksPath=/dev/null','-c','commit.gpgSign=false',
              '-c','user.name=LIVS packet','-c','user.email=worker@invalid.example','-C',path,*cmd],
              env={'PATH':os.environ['PATH'],'HOME':str(path),'GIT_CONFIG_NOSYSTEM':'1',
                   'GIT_AUTHOR_DATE':'2000-01-01T00:00:00Z','GIT_COMMITTER_DATE':'2000-01-01T00:00:00Z'}).decode().strip()

def copy(src,dst):
    assert not src.is_symlink()
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,dst)

def packet(path,case,skills):
    path.mkdir(mode=0o700)
    git(path,'init','-q','--template=','-b','task')
    for name in skills:
        sub=P('.agents/skills')/name/'SKILL.md'
        source=REPO/sub
        assert sha(source.read_bytes())==SKILLS[name]['sha256']
        copy(source,path/sub)
    if case!='catalog':
        instructions=BASE/'setup/worker-instructions.txt'
        assert sha(instructions.read_bytes())==INPUTS['AGENTS.md']
        copy(instructions,path/'AGENTS.md')
        src=BASE/'inputs'/case
        assert 'task.txt' in INPUTS[case]
        for rel,digest in INPUTS[case].items():
            p=src/rel
            assert p.resolve().is_relative_to(src) and p.resolve()==p
            assert sha(p.read_bytes())==digest
            copy(p,path/'input'/rel)
        (path/'out').mkdir()
    files=manifest(path)
    git(path,'add','-f','--','.')
    git(path,'commit','-q','-m','Deterministic task snapshot')
    assert not git(path,'remote')
    assert not git(path,'status','--porcelain')
    assert not (path/'.git/objects/info/alternates').exists()
    assert git(path,'rev-list','--count','--all')=='1'
    assert set(git(path,'ls-files').splitlines())==set(files)
    # Ensure there are no dangling blobs from a previous worktree or alternate.
    blobs={line.split()[0] for line in git(path,'cat-file','--batch-all-objects','--batch-check').splitlines()
           if line.split()[1]=='blob'}
    assert blobs=={line.split()[1] for line in git(path,'ls-files','-s').splitlines()}
    return {'head':git(path,'rev-parse','HEAD'),'skills':sorted(skills),'files':files}

def build(parent,case):
    if case=='catalog':
        return {'catalog':packet(parent/'catalog','catalog',list(SKILLS))}
    index={}
    for code,arm in zip(CODES[case],ARMS,strict=True):
        names=COMMON[case]+([TARGET[case]] if arm=='B' else [])
        index[code]=packet(parent/code,case,names)
    first,second,third,fourth=index.values()
    assert first==fourth and second==third
    diff=f'.agents/skills/{TARGET[case]}/SKILL.md'
    assert second['files']==dict(first['files'],**{diff:SKILLS[TARGET[case]]['sha256']})
    # The complete fixed instructions and neutral data are checked, not just file names.
    for rel in first['files']:
        p=parent/CODES[case][0]/rel
        if p.suffix.lower() in ('.png','.jpg'):
            continue
        text=p.read_text()
        for token in (TARGET[case],'skill-eval-standard','read-classes.csv','review-r03.md','judge/',
                      'recalculated.csv','ear_lobe_screen_right,visible','within_read_interval'):
            assert token not in text,(rel,token)
    assert SKILLS[TARGET[case]]['sha256'] not in first['files'].values()
    return index

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('parent',type=P)
    parser.add_argument('cases',nargs='+',choices=['catalog','g1','form'])
    args=parser.parse_args()
    top=args.parent.resolve()
    if REPO==top or REPO in top.parents:
        parser.error('Use a fresh directory outside the project.')
    top.mkdir(mode=0o700,parents=True,exist_ok=False)
    for case in args.cases:
        index=build(top,case)
        (top/(case+'.json')).write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n')
        for name,entry in index.items():
            print(case,name,entry['head'],len(entry['files']),'files',len(entry['skills']),'skills')
